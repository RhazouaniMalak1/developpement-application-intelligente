"""Benchmark hors production sur validation chronologique uniquement."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_fscore_support

from delivai.compare import threshold
from delivai.config import SEED
from delivai.data import couper_validation, load_data, split
from delivai.features import features
from delivai.models import candidates
from delivai.train import build_preprocessing


def estimators(ratio):
    from catboost import CatBoostClassifier
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier

    yield "logreg", candidates()["logreg"]
    params = dict(
        n_estimators=150,
        learning_rate=0.06,
        max_depth=6,
        random_state=SEED,
        scale_pos_weight=ratio,
    )
    yield (
        "catboost",
        CatBoostClassifier(
            **params, thread_count=4, verbose=False, allow_writing_files=False
        ),
    )
    yield "xgboost", XGBClassifier(**params, tree_method="hist", n_jobs=4)
    yield "lightgbm", LGBMClassifier(**params, n_jobs=4, verbosity=-1)


def metrics(labels, scores):
    t = threshold(labels, scores)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, scores >= t, average="binary", zero_division=0
    )
    return dict(
        threshold=t,
        precision=precision,
        recall=recall,
        f1=f1,
        average_precision=average_precision_score(labels, scores),
    )


def main():
    extra = features()
    x, _, y, _ = split(load_data())
    x, v, y, z = couper_validation(x, y)
    ratio = (y == 0).sum() / (y == 1).sum()
    rows = []
    for group, cols in [
        ("reference", []),
        ("colis", list(extra.columns[:6])),
        ("ensemble", list(extra)),
    ]:
        train, val = x.join(extra[cols]), v.join(extra[cols])
        prep = build_preprocessing(train)
        a = prep.fit_transform(train)
        b = prep.transform(val)
        for name, clf in estimators(float(ratio)):
            clf.fit(a, y)
            scores = np.asarray(clf.predict_proba(b))[:, 1]
            row = dict(model=name, features=group, **metrics(z, scores))
            rows.append(row)
            print(name, group, round(row["f1"], 4), flush=True)
    results = pd.DataFrame(rows).sort_values("f1", ascending=False)
    results.to_csv(Path("build/validation_boost.csv"), index=False)
    print(results.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
