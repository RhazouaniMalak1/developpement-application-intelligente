"""Étude du jeu d'expédition, adaptée au protocole local.

Le test n'est scoré qu'après le choix sur la validation.
Usage, depuis projet_github : python data/etude_jeu.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "data" / "expeditions_kaggle.csv"
SORTIE = RACINE / "reports" / "adaptation_jeu"
GRAPHIQUES = SORTIE / "plots"
CIBLE = "Reached.on.Time_Y.N"
SEED = 42
SEUILS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)
GAIN_MIN = 0.02


def charger() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    df.columns = [c.strip() for c in df.columns]
    if CIBLE not in df.columns:
        raise RuntimeError("Cible absente.")
    return df


def preparer(X: pd.DataFrame) -> ColumnTransformer:
    nums = X.select_dtypes(include=["number"]).columns.tolist()
    cats = X.select_dtypes(exclude=["number"]).columns.tolist()
    return ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), nums),
            ("cat", Pipeline([
                ("imp", SimpleImputer(strategy="most_frequent")),
                ("oh", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]), cats),
        ]
    )


def candidats() -> dict[str, object]:
    modeles = {
        "baseline": DummyClassifier(strategy="most_frequent"),
        "logreg": LogisticRegression(max_iter=1000, random_state=SEED),
        "logreg_equilibree": LogisticRegression(
            C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED
        ),
        "foret": RandomForestClassifier(n_estimators=200, max_depth=10, random_state=SEED),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_depth=6, random_state=SEED),
    }
    try:
        from xgboost import XGBClassifier
        modeles["xgboost"] = XGBClassifier(
            n_estimators=120, max_depth=3, learning_rate=0.05,
            random_state=SEED, eval_metric="logloss",
        )
    except ImportError:
        pass
    try:
        from lightgbm import LGBMClassifier
        modeles["lightgbm"] = LGBMClassifier(
            n_estimators=120, num_leaves=15, learning_rate=0.05,
            random_state=SEED, verbose=-1,
        )
    except ImportError:
        pass
    return modeles


def scores(y, proba, seuil) -> dict[str, float]:
    pred = (proba >= seuil).astype(int)
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "f1_macro": float(f1_score(y, pred, average="macro", zero_division=0)),
        "roc_auc": float(roc_auc_score(y, proba)),
        "pr_auc": float(average_precision_score(y, proba)),
        "brier": float(brier_score_loss(y, proba)),
    }


def choisir_seuil(y, proba) -> tuple[float, float]:
    meilleur = None
    for seuil in SEUILS:
        mesure = scores(y, proba, seuil)
        cle = (mesure["f1_macro"], mesure["recall"], seuil)
        if meilleur is None or cle > meilleur[0]:
            meilleur = (cle, seuil, mesure["f1_macro"])
    return meilleur[1], meilleur[2]


def proba_positive(pipe, X) -> np.ndarray:
    if hasattr(pipe, "predict_proba"):
        return pipe.predict_proba(X)[:, 1]
    return pipe.predict(X).astype(float)


def entrainer(nom, estimateur, X_train, y_train):
    pipe = Pipeline([("preparation", preparer(X_train)), ("modele", estimateur)])
    pipe.fit(X_train, y_train)
    return pipe


def profil(df: pd.DataFrame) -> None:
    lignes = []
    for col in df.columns:
        lignes.append({
            "colonne": col,
            "manquants": int(df[col].isna().sum()),
            "n_uniques": int(df[col].nunique()),
            "dtype": str(df[col].dtype),
        })
    pd.DataFrame(lignes).to_csv(SORTIE / "profil_colonnes.csv", index=False)
    assoc = []
    y = df[CIBLE]
    for col in df.columns:
        if col in {"ID", CIBLE}:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            assoc.append({"variable": col, "modalite": "", "n": len(df), "taux_retard": float(y.mean()), "correlation": float(df[col].corr(y))})
        else:
            for modalite, bloc in df.groupby(col):
                assoc.append({
                    "variable": col,
                    "modalite": str(modalite),
                    "n": int(len(bloc)),
                    "taux_retard": float(bloc[CIBLE].mean()),
                    "correlation": np.nan,
                })
    pd.DataFrame(assoc).to_csv(SORTIE / "association_variables.csv", index=False)
    poids = df.copy()
    poids["tranche_poids"] = pd.cut(poids["Weight_in_gms"], [0, 2000, 4000, 6000, 10000])
    poids.groupby("tranche_poids", observed=False)[CIBLE].agg(["size", "mean"]).reset_index().to_csv(
        SORTIE / "retard_par_poids.csv", index=False
    )


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    GRAPHIQUES.mkdir(parents=True, exist_ok=True)
    df = charger()
    profil(df)
    y = df[CIBLE]
    X = df.drop(columns=["ID", CIBLE])
    X_reste, X_test, y_reste, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_reste, y_reste, test_size=0.2, random_state=SEED, stratify=y_reste
    )
    pd.DataFrame([{
        "n": len(df),
        "taux_retard": float(y.mean()),
        "n_train": len(X_train),
        "n_validation": len(X_val),
        "n_test": len(X_test),
        "taux_train": float(y_train.mean()),
        "taux_validation": float(y_val.mean()),
        "taux_test": float(y_test.mean()),
    }]).to_csv(SORTIE / "decoupage.csv", index=False)

    lignes = []
    ajustees = {}
    for nom, estimateur in candidats().items():
        pipe = entrainer(nom, estimateur, X_train, y_train)
        proba_val = proba_positive(pipe, X_val)
        seuil, f1_macro_val = choisir_seuil(y_val, proba_val)
        mesure = scores(y_val, proba_val, seuil)
        lignes.append({"modele": nom, "seuil": seuil, **{f"val_{k}": v for k, v in mesure.items()}})
        ajustees[nom] = pipe
        print(nom, "seuil", seuil, "f1_macro_val", round(f1_macro_val, 4), flush=True)
    comparaison = pd.DataFrame(lignes)
    comparaison.to_csv(SORTIE / "comparaison_validation.csv", index=False)

    reference = comparaison.loc[comparaison["modele"] == "foret"].iloc[0]
    eligibles = comparaison[comparaison["val_f1_macro"] >= reference["val_f1_macro"] + GAIN_MIN]
    if eligibles.empty:
        retenu = "foret"
    else:
        retenu = str(eligibles.sort_values(["val_f1_macro", "val_recall"], ascending=False).iloc[0]["modele"])
    seuil_retenu = float(comparaison.loc[comparaison["modele"] == retenu, "seuil"].iloc[0])

    controles = []
    for nom, colonnes in (
        ("sans_genre", [c for c in X_train.columns if c != "Gender"]),
        ("sans_note_ni_appels", [c for c in X_train.columns if c not in {"Customer_rating", "Customer_care_calls"}]),
    ):
        pipe = entrainer("foret", RandomForestClassifier(n_estimators=200, max_depth=10, random_state=SEED), X_train[colonnes], y_train)
        proba_val = proba_positive(pipe, X_val[colonnes])
        seuil, _ = choisir_seuil(y_val, proba_val)
        mesure = scores(y_val, proba_val, seuil)
        controles.append({"controle": nom, "seuil": seuil, **{f"val_{k}": v for k, v in mesure.items()}})
    pd.DataFrame(controles).to_csv(SORTIE / "controles_validation.csv", index=False)

    # Le test est lu seulement maintenant.
    test_lignes = []
    for nom, pipe in ajustees.items():
        seuil = float(comparaison.loc[comparaison["modele"] == nom, "seuil"].iloc[0])
        proba = proba_positive(pipe, X_test)
        mesure = scores(y_test, proba, seuil)
        test_lignes.append({"modele": nom, "seuil": seuil, **mesure})
    pd.DataFrame(test_lignes).to_csv(SORTIE / "scores_test.csv", index=False)

    pipe = ajustees[retenu]
    proba = proba_positive(pipe, X_test)
    pred = (proba >= seuil_retenu).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[0, 1]).ravel()
    erreurs = X_test.copy()
    erreurs["retard"] = y_test.to_numpy()
    erreurs["pred"] = pred
    erreurs["score"] = proba
    erreurs["cas"] = np.where(
        (erreurs["retard"] == 1) & (erreurs["pred"] == 1), "vrai_positif",
        np.where(
            (erreurs["retard"] == 0) & (erreurs["pred"] == 1), "faux_positif",
            np.where((erreurs["retard"] == 1) & (erreurs["pred"] == 0), "faux_negatif", "vrai_negatif"),
        ),
    )
    profils = []
    for cas, bloc in erreurs.groupby("cas"):
        profils.append({
            "cas": cas,
            "n": int(len(bloc)),
            "poids_median": float(bloc["Weight_in_gms"].median()),
            "remise_mediane": float(bloc["Discount_offered"].median()),
            "cout_median": float(bloc["Cost_of_the_Product"].median()),
            "note_moyenne": float(bloc["Customer_rating"].mean()),
            "appels_moyens": float(bloc["Customer_care_calls"].mean()),
            "part_route": float((bloc["Mode_of_Shipment"] == "Road").mean()),
        })
    pd.DataFrame(profils).to_csv(SORTIE / "erreurs_profil.csv", index=False)
    decoupes = []
    for col in ("Warehouse_block", "Mode_of_Shipment", "Product_importance", "Gender"):
        for (valeur, cas), bloc in erreurs.groupby([col, "cas"]):
            decoupes.append({"variable": col, "valeur": str(valeur), "cas": cas, "n": int(len(bloc))})
    pd.DataFrame(decoupes).to_csv(SORTIE / "erreurs_decoupes.csv", index=False)
    pd.DataFrame([{
        "retenu": retenu,
        "seuil": seuil_retenu,
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "regle": "gain_f1_macro_validation_0.02",
    }]).to_csv(SORTIE / "choix.json".replace(".json", ".csv"), index=False)

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ordre = comparaison.sort_values("val_f1_macro")
    ax.barh(ordre["modele"], ordre["val_f1_macro"])
    ax.set_xlabel("F1-macro de validation")
    ax.set_title("Comparaison des modèles sur la validation")
    fig.tight_layout()
    fig.savefig(GRAPHIQUES / "f1_macro_validation.png", dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.hist(proba[y_test.to_numpy() == 0], bins=20, alpha=0.7, label="à l'heure")
    ax.hist(proba[y_test.to_numpy() == 1], bins=20, alpha=0.7, label="en retard")
    ax.set_xlabel("Score du modèle retenu")
    ax.set_ylabel("Commandes du test")
    ax.legend()
    ax.set_title("Scores sur le test, après le choix")
    fig.tight_layout()
    fig.savefig(GRAPHIQUES / "scores_test.png", dpi=120)
    plt.close(fig)
    print("RETENU", retenu, seuil_retenu, flush=True)


if __name__ == "__main__":
    main()
