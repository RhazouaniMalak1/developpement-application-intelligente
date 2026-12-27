"""Comparaison du déséquilibre des classes sur la validation chronologique."""

from pathlib import Path
import pandas as pd
from sklearn.preprocessing import StandardScaler

from delivai.boost import metrics
from delivai.config import SEED
from delivai.data import couper_validation, load_data, split
from delivai.models import candidates
from delivai.train import build_preprocessing


def sample(x, y, method, ratio):
    from imblearn.over_sampling import SMOTENC
    from imblearn.under_sampling import RandomUnderSampler

    if method == "under":
        return RandomUnderSampler(
            sampling_strategy=ratio, random_state=SEED
        ).fit_resample(x, y)
    if method != "smotenc":
        raise ValueError(method)
    # Distances calculées sur des variables de même échelle.
    frame = x.copy()
    cats = list(frame.select_dtypes(exclude="number")) + ["meme_etat"]
    nums = [c for c in frame if c not in cats]
    scaler = StandardScaler()
    frame[nums] = scaler.fit_transform(frame[nums].fillna(frame[nums].median()))
    frame[cats] = frame[cats].fillna(frame[cats].mode().iloc[0])
    res, labels = SMOTENC(
        categorical_features=cats, sampling_strategy=ratio, random_state=SEED
    ).fit_resample(frame, y)
    res[nums] = scaler.inverse_transform(res[nums])
    for col in ["nb_articles", "delai_promis_jours"]:
        res[col] = res[col].round().astype(int)
    res["meme_etat"] = (res.etat_client == res.etat_vendeur).astype(int)
    return res, labels


def datasets(x, y):
    yield "original", x, y
    for method in ["under", "smotenc"]:
        for ratio in [0.25, 0.5]:
            yield f"{method}_{ratio}", *sample(x, y, method, ratio)


def main():
    from lightgbm import LGBMClassifier

    x, _, y, _ = split(load_data())
    x, v, y, z = couper_validation(x, y)
    rows = []
    for method, train, labels in datasets(x, y):
        prep = build_preprocessing(train)
        a, b = prep.fit_transform(train), prep.transform(v)
        for weight in [1, 3, 6, "balanced"] if method == "original" else [1]:
            factor = (
                float((labels == 0).sum() / (labels == 1).sum())
                if weight == "balanced"
                else weight
            )
            cw = "balanced" if weight == "balanced" else {0: 1, 1: factor}
            models = {
                "logreg": candidates()["logreg"].set_params(class_weight=cw),
                "lightgbm": LGBMClassifier(
                    n_estimators=150,
                    max_depth=6,
                    learning_rate=0.06,
                    random_state=SEED,
                    n_jobs=4,
                    verbosity=-1,
                    scale_pos_weight=factor,
                ),
            }
            for name, clf in models.items():
                clf.fit(a, labels)
                scores = clf.predict_proba(b)[:, 1]
                row = dict(
                    model=name,
                    sampling=method,
                    weight=weight,
                    n=len(train),
                    **metrics(z, scores),
                )
                rows.append(row)
                print(name, method, weight, round(row["f1"], 4), flush=True)
    table = pd.DataFrame(rows).sort_values("f1", ascending=False)
    Path("build").mkdir(exist_ok=True)
    table.to_csv("build/validation_imbalance.csv", index=False)
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
