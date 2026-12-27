"""Recherche temporelle hors production sur les onze variables initiales."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import TimeSeriesSplit

from delivai.config import SEED, TIME_COLUMN
from delivai.data import load_data, split, couper_validation
from delivai.models import candidates
from delivai.train import build_preprocessing

GRID = np.arange(1, 100) / 100


def known(dates, days, start):
    return dates.dt.normalize() + pd.to_timedelta(days + 1, unit="D") <= start


def fold(x, v, y, z, dates):
    keep = known(dates.loc[x.index], x.delai_promis_jours, dates.loc[v.index].min())
    prep = build_preprocessing(x.loc[keep])
    a = csr_matrix(prep.fit_transform(x.loc[keep]))
    b = csr_matrix(prep.transform(v))
    return a, b, y.loc[keep].to_numpy(), z.to_numpy()


def curve(y, scores):
    pred = scores[:, None] >= GRID
    tp = pred[y == 1].sum(axis=0)
    return 2 * tp / np.maximum(1, pred.sum(axis=0) + y.sum())


def suggest(trial, name):
    params = dict(weight=trial.suggest_float("weight", 1, 15, log=True))
    if name == "logreg":
        params["C"] = trial.suggest_float("C", 0.001, 5, log=True)
    else:
        params.update(
            n_estimators=trial.suggest_int("n_estimators", 60, 180, step=30),
            num_leaves=trial.suggest_int("num_leaves", 6, 31),
            learning_rate=trial.suggest_float("learning_rate", 0.025, 0.15, log=True),
            min_child_samples=trial.suggest_int("min_child_samples", 20, 200),
        )
    return params


def predict(name, params, block):
    a, b, y, _ = block
    p = params.copy()
    w = p.pop("weight")
    if name == "logreg":
        model = candidates()["logreg"].set_params(
            class_weight="balanced" if w == "balanced" else {0: 1, 1: w}, **p
        )
    else:
        from lightgbm import LGBMClassifier

        model = LGBMClassifier(
            **p, scale_pos_weight=w, random_state=SEED, n_jobs=4, verbosity=-1
        )
    model.fit(a, y)
    return model.predict_proba(b)[:, 1]


def optimize(name, folds, out):
    import optuna

    def objective(trial):
        p = suggest(trial, name)
        curves = np.stack([curve(f[-1], predict(name, p, f)) for f in folds])
        i = int(curves.mean(axis=0).argmax())
        trial.set_user_attr("threshold", float(GRID[i]))
        trial.set_user_attr("fold_f1", curves[:, i].tolist())
        return float(curves[:, i].mean())

    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=SEED, n_startup_trials=6),
    )
    if name == "logreg":
        study.enqueue_trial(dict(weight=6.0, C=0.1))
    study.optimize(objective, n_trials=15)
    study.trials_dataframe().to_csv(out / f"{name}.csv", index=False)
    t = study.best_trial
    return dict(model=name, params=t.params, **t.user_attrs)


def main():
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    out = Path("build/optuna")
    out.mkdir(parents=True, exist_ok=True)
    df = load_data()
    dates = pd.to_datetime(df[TIME_COLUMN])
    x, _, y, _ = split(df)
    x, v, y, z = couper_validation(x, y)
    folds = [
        fold(x.iloc[i], x.iloc[j], y.iloc[i], y.iloc[j], dates)
        for i, j in TimeSeriesSplit(n_splits=3, test_size=len(x) // 6).split(x)
    ]
    rows = [
        dict(model="logreg", params=dict(weight="balanced", C=0.1), threshold=0.6),
        dict(model="logreg", params=dict(weight=6, C=0.1), threshold=0.4489),
    ]
    for row in rows:
        row["fold_f1"] = [
            float(
                precision_recall_fscore_support(
                    f[-1],
                    predict("logreg", row["params"], f) >= row["threshold"],
                    average="binary",
                    zero_division=0,
                )[2]
            )
            for f in folds
        ]
    rows.extend(optimize(name, folds, out) for name in ["logreg", "lightgbm"])
    last = fold(x, v, y, z, dates)
    for row in rows:
        scores = predict(row["model"], row["params"], last)
        p, r, f, _ = precision_recall_fscore_support(
            last[-1], scores >= row["threshold"], average="binary", zero_division=0
        )
        row.update(
            mean_f1=float(np.mean(row["fold_f1"])),
            precision=float(p),
            recall=float(r),
            f1=float(f),
        )
        print(row, flush=True)
    (out / "results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
