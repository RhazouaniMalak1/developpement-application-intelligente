"""Compare des variantes sur validation et exporte le candidat hors production."""

import json
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_recall_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from delivai.config import SEED, TARGET
from delivai.data import couper_validation, load_data, split
from delivai.models import candidates
from delivai.train import build_preprocessing, evaluate


def threshold(y, scores):
    precision, recall, cutoffs = precision_recall_curve(y, scores)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(cutoffs[np.argmax(f1[:-1])])


def variants(x):
    yield (
        "logreg_threshold",
        make_pipeline(build_preprocessing(x), candidates()["logreg"]),
    )
    numeric = list(x.select_dtypes(include="number"))
    categorical = [c for c in x if c not in numeric]
    for name, estimator in [
        (
            "logreg_log",
            LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000),
        ),
        (
            "boost_shallow",
            HistGradientBoostingClassifier(
                max_leaf_nodes=8, min_samples_leaf=100, random_state=SEED
            ),
        ),
        (
            "boost_balanced",
            HistGradientBoostingClassifier(
                max_leaf_nodes=8,
                min_samples_leaf=100,
                class_weight="balanced",
                random_state=SEED,
            ),
        ),
    ]:
        prep = ColumnTransformer(
            [
                (
                    "num",
                    make_pipeline(
                        SimpleImputer(strategy="median"),
                        FunctionTransformer(np.log1p),
                        StandardScaler(),
                    ),
                    numeric,
                ),
                (
                    "cat",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                    categorical,
                ),
            ]
        )
        yield name, make_pipeline(prep, estimator)


def main():
    x, test, y, actual = split(load_data())
    x, val, y, labels = couper_validation(x, y)
    print("Taux de retard entraînement / validation", y.mean(), labels.mean())
    results = {}
    models = {}
    for name, model in variants(x):
        model.fit(x, y)
        scores = model.predict_proba(val)[:, 1]
        if name == "logreg_threshold":
            missed = (labels == 1) & (scores < 0.6)
            print(
                "Retards manqués par état",
                val.loc[missed, "etat_client"].value_counts().head(),
            )
        cutoff = threshold(labels, scores)
        results[name] = dict(evaluate(model, val, labels, cutoff), threshold=cutoff)
        blocks = np.array_split(np.arange(len(labels)), 4)
        for t in [0.6, cutoff] if name == "logreg_threshold" else [cutoff]:
            print(
                "F1 par quart chronologique",
                t,
                [
                    round(float(f1_score(labels.iloc[i], scores[i] >= t)), 4)
                    for i in blocks
                ],
            )
        models[name] = model
        print(name, results[name], flush=True)
    winner = max(results, key=lambda k: results[k]["f1"])
    best = models[winner]
    cutoff = results[winner]["threshold"]
    metrics = evaluate(best, test, actual, cutoff)
    print(winner, metrics, actual.mean())
    out = Path("build/candidate")
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(best, out / "model.joblib")
    info = dict(
        model_name=winner,
        task="classification",
        target=TARGET,
        main_metric="f1",
        threshold=cutoff,
        features=list(x),
        metrics=results[winner],
        metrics_test=metrics,
        selection="validation_chronologique",
        sklearn_version=sklearn.__version__,
        validation_candidates=results,
    )
    (out / "model_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
