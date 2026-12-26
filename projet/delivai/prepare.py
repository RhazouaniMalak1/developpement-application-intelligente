"""Prépare la table d'entraînement hors ligne à partir du CSV Olist."""
from pathlib import Path

import pandas as pd

from delivai.config import TARGET, TIME_COLUMN
from delivai.data import feature_columns, load_data


def main() -> None:
    df = load_data()
    if df.empty or not df[TARGET].isin([0, 1]).all():
        raise ValueError("Cible binaire vide ou invalide")
    if pd.to_datetime(df[TIME_COLUMN]).isna().any():
        raise ValueError("Date d'achat manquante")
    columns = [TIME_COLUMN, *feature_columns(df), TARGET]
    output = Path("build/training.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    df[columns].to_csv(output, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
