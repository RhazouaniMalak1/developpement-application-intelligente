from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from delivai.config import (
    DATA_PATH,
    DROP_COLUMNS,
    SEED,
    SPLIT,
    TARGET,
    TASK,
    TEST_SIZE,
    TIME_COLUMN,
)


def feature_columns(df: pd.DataFrame) -> list[str]:
    """Retourne la liste des colonnes d'entrée (sans la cible ni les IDs)."""
    excluded = {TARGET, *DROP_COLUMNS}
    if TIME_COLUMN:
        excluded.add(TIME_COLUMN)
    return [col for col in df.columns if col not in excluded]


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    """Charge le CSV, vérifie la cible et supprime les lignes sans cible."""
    df = pd.read_csv(path)
    if TARGET not in df.columns:
        raise ValueError(f"Colonne cible '{TARGET}' introuvable dans {path}")
    return df.dropna(subset=[TARGET]).reset_index(drop=True)


def split(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Découpe les données en jeu d'entraînement et jeu de test."""
    cols = feature_columns(df)
    X = df[cols]
    y = df[TARGET]

    if SPLIT == "chronologique":
        if not TIME_COLUMN or TIME_COLUMN not in df.columns:
            raise ValueError("TIME_COLUMN doit être défini pour un split chronologique")
        order = pd.to_datetime(df[TIME_COLUMN]).argsort()
        X = X.iloc[order].reset_index(drop=True)
        y = y.iloc[order].reset_index(drop=True)
        cut = int(len(df) * (1 - TEST_SIZE))
        return X.iloc[:cut], X.iloc[cut:], y.iloc[:cut], y.iloc[cut:]

    stratify = y if TASK == "classification" else None
    return train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=SEED,
        stratify=stratify,
    )