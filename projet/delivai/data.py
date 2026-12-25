from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from delivai.config import (
    DATA_PATH,
    FEATURES,
    SEED,
    SPLIT,
    TARGET,
    TASK,
    TEST_SIZE,
    TIME_COLUMN,
    VAL_FRACTION,
)


def feature_columns(df: pd.DataFrame) -> list[str]:
    """Colonnes d'entrée. La date sert au découpage, pas à la prédiction."""
    missing = [col for col in FEATURES if col not in df.columns]
    if missing:
        raise ValueError(f"Colonnes absentes : {missing}")
    return list(FEATURES)


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    """Charge le CSV Olist, vérifie la cible et supprime les lignes sans cible."""
    df = pd.read_csv(path)
    if TARGET not in df.columns:
        raise ValueError(f"Colonne cible '{TARGET}' introuvable dans {path}")
    return df.dropna(subset=[TARGET]).reset_index(drop=True)


def split(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Découpe entraînement et test. Le test chronologique garde les achats les plus récents."""
    cols = feature_columns(df)
    if SPLIT == "chronologique":
        if not TIME_COLUMN or TIME_COLUMN not in df.columns:
            raise ValueError("TIME_COLUMN doit être défini pour un split chronologique")
        order = pd.to_datetime(df[TIME_COLUMN]).argsort()
        ordered = df.iloc[order]
        cut = int(len(ordered) * (1 - TEST_SIZE))
        train = ordered.iloc[:cut]
        test = ordered.iloc[cut:]
        return train[cols], test[cols], train[TARGET], test[TARGET]

    X = df[cols]
    y = df[TARGET]
    stratify = y if TASK == "classification" else None
    return train_test_split(
        X, y, test_size=TEST_SIZE, random_state=SEED, stratify=stratify
    )


def couper_validation(
    X_train: pd.DataFrame, y_train: pd.Series, fraction: float = VAL_FRACTION
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Garde la fin du bloc d'entraînement pour choisir le modèle et le seuil."""
    n_val = int(len(X_train) * fraction)
    if n_val < 1 or n_val >= len(X_train):
        raise ValueError("La validation laisserait l'entraînement vide.")
    return (
        X_train.iloc[:-n_val],
        X_train.iloc[-n_val:],
        y_train.iloc[:-n_val],
        y_train.iloc[-n_val:],
    )
