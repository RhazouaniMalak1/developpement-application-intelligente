import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from delivai.config import DATA_PATH, get_settings

DRIFT_FEATURES = [
    "Customer_care_calls",
    "Customer_rating",
    "Cost_of_the_Product",
    "Prior_purchases",
    "Discount_offered",
    "Weight_in_gms",
]


def mean_shift(ref: pd.Series, cur: pd.Series) -> float:
    """Écart des moyennes normalisé par l'écart-type de référence."""
    std = float(ref.std())
    if std == 0.0 or pd.isna(std):
        return 0.0
    return abs(float(cur.mean()) - float(ref.mean())) / std


def detect_drift(
    ref_df: pd.DataFrame,
    logs_path: Path,
    threshold: float = 0.5,
    min_samples: int = 30,
) -> tuple[bool, dict[str, float]]:
    """Compare les prédictions journalisées aux données d'entraînement."""
    if not logs_path.exists():
        raise FileNotFoundError(f"Journal absent : {logs_path}")

    rows = [
        json.loads(line)
        for line in logs_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(rows) < min_samples:
        raise ValueError(
            f"Il faut au moins {min_samples} relevés journalisés (actuel : {len(rows)})."
        )

    cur_df = pd.DataFrame(rows)
    shifts: dict[str, float] = {}
    drifted = False

    for col in DRIFT_FEATURES:
        if col in ref_df.columns and col in cur_df.columns:
            val = round(mean_shift(ref_df[col], cur_df[col]), 4)
            shifts[col] = val
            if val > threshold:
                drifted = True

    return drifted, shifts


def main() -> None:
    parser = argparse.ArgumentParser(description="Détection de dérive DelivAI")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--min-samples", type=int, default=30)
    args = parser.parse_args()

    settings = get_settings()
    logs_path = settings.logs_dir / "predictions.jsonl"
    ref_df = pd.read_csv(DATA_PATH)

    try:
        drifted, shifts = detect_drift(
            ref_df, logs_path, threshold=args.threshold, min_samples=args.min_samples
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Impossible de calculer la dérive : {exc}")
        sys.exit(2)

    for col, val in shifts.items():
        etat = "DÉRIVE" if val > args.threshold else "OK"
        print(f"{col:22s} {val:.4f}  {etat}")

    sys.exit(1 if drifted else 0)


if __name__ == "__main__":
    main()