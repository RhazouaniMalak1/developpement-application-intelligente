"""SHAP linéaire et suivi des prédictions, sans écriture dans le journal."""

from functools import lru_cache
from math import sqrt

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from delivai.config import FEATURES, TIME_COLUMN
from delivai.data import couper_validation, load_data, split


@lru_cache(maxsize=1)
def reference():
    data = load_data()
    train, test, y, actual = split(data)
    train, _, _, _ = couper_validation(train, y)
    return train, test, actual, data.loc[test.index, TIME_COLUMN]


@lru_cache(maxsize=1)
def background(model):
    # Moyenne de la transformation apprise, sans matérialiser toute la matrice dense.
    train = reference()[0]
    prep = model[0]
    mean = sum(
        prep.transform(train.iloc[i : i + 2048]).sum(axis=0)
        for i in range(0, len(train), 2048)
    ) / len(train)
    return mean


def explain(model, shipment):
    """SHAP interventionnel exact sur le logit, indicatrices regroupées par champ."""
    prep, clf = model[0], model[-1]
    if not isinstance(clf, LogisticRegression):
        raise ValueError("Explication réservée à la régression logistique.")
    mean = background(model)
    row = pd.DataFrame([shipment], columns=FEATURES)
    phi = (prep.transform(row)[0] - mean) * clf.coef_[0]
    base = float(clf.intercept_[0] + mean @ clf.coef_[0])
    groups = {}
    for name, transform, cols in prep.transformers_:
        if name == "num":
            groups.update(
                zip(cols, phi[prep.output_indices_[name]].tolist(), strict=True)
            )
        elif name == "cat":
            offset = prep.output_indices_[name].start
            for col, levels in zip(
                cols, transform.named_steps["encoder"].categories_, strict=True
            ):
                groups[col] = float(phi[offset : offset + len(levels)].sum())
                offset += len(levels)
    return dict(
        base_logit=base, contributions=groups, reference_size=len(reference()[0])
    )


def drift(ref, current):
    """Distance de variation totale sur modalités ou déciles de référence."""
    result = []
    for col in FEATURES:
        a, b = ref[col], current[col]
        if pd.api.types.is_numeric_dtype(a) and a.nunique() > 10:
            cuts = np.unique(a.quantile(np.arange(1, 10) / 10))
            bins = np.r_[-np.inf, cuts, np.inf]
            labels = [f"({lo:g}, {hi:g}]" for lo, hi in zip(bins, bins[1:])]
            a, b = [pd.cut(s, bins, labels=labels) for s in (a, b)]

        def rates(s):
            return s.astype("string").fillna("Manquant").value_counts(normalize=True)

        p, q = rates(a).align(rates(b), fill_value=0)
        diff = (p - q).abs()
        key = diff.idxmax()
        distance = float(diff.sum() / 2)
        # Marge indicative pour les nombreuses modalités et les petits effectifs.
        limit = max(0.15, sqrt((len(p) - 1) * (1 / len(a) + 1 / len(b))))
        result.append(
            dict(
                feature=col,
                distance=distance,
                limit=limit,
                alert=distance >= limit if len(b) >= 100 else None,
                group=str(key),
                reference=float(p[key]),
                current=float(q[key]),
            )
        )
    return sorted(result, key=lambda r: r["distance"], reverse=True)


def summary(frame):
    alerts = frame["is_late"].astype(bool)
    actual = frame["statut_reel"]
    tp = int((alerts & actual.eq(1)).sum())
    fp = int((alerts & actual.eq(0)).sum())
    fn = int((~alerts & actual.eq(1)).sum())

    def ratio(a, b):
        return a / b if b else None

    return dict(
        n=len(frame),
        labeled=int(actual.count()),
        alerts=int(alerts.sum()),
        late_rate=ratio(int(actual.eq(1).sum()), int(actual.count())),
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
    )


def report(ref, current, outcomes):
    if outcomes.empty:
        return {"n": 0, "drift": [], "trend": []}
    dates = pd.to_datetime(outcomes["date"], utc=True, format="mixed")
    trend = [
        dict(day=str(day), **summary(group))
        for day, group in outcomes.groupby(dates.dt.date)
    ]
    return {
        **summary(outcomes),
        "reference_size": len(ref),
        "trend": trend,
        "drift": drift(ref, current),
    }


def monitor(rows, days):
    frame = pd.DataFrame(rows)
    if not frame.empty and days:
        dates = pd.to_datetime(frame.date, utc=True, format="mixed")
        frame = frame.loc[dates >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)]
    current = pd.DataFrame(frame.commande.tolist()) if not frame.empty else None
    return report(reference()[0], current, frame)


@lru_cache(maxsize=1)
def historical(predictor):
    train, test, y, dates = reference()
    scores = np.concatenate(
        [
            predictor.model.predict_proba(test.iloc[i : i + 2048])[:, 1]
            for i in range(0, len(test), 2048)
        ]
    )
    outcomes = pd.DataFrame(
        dict(date=dates, is_late=scores >= predictor.threshold, statut_reel=y)
    )
    return report(train, test, outcomes)
