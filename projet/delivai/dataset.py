import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from delivai.config import DATA_PATH, SEED


def make_dataset(n: int = 600, seed: int = SEED) -> pd.DataFrame:
    """Génère un jeu de livraisons synthétique (utile en CI sans DVC remote)."""
    rng = np.random.default_rng(seed)
    discount = rng.integers(1, 65, size=n)
    weight = rng.integers(1000, 7500, size=n)
    calls = rng.integers(2, 8, size=n)

    proba_late = np.where(discount > 10, 0.92, 0.35)
    late = (rng.random(n) < proba_late).astype(int)

    return pd.DataFrame(
        {
            "ID": np.arange(1, n + 1),
            "Warehouse_block": rng.choice(["A", "B", "C", "D", "F"], size=n),
            "Mode_of_Shipment": rng.choice(["Flight", "Road", "Ship"], size=n),
            "Customer_care_calls": calls,
            "Customer_rating": rng.integers(1, 6, size=n),
            "Cost_of_the_Product": rng.integers(95, 310, size=n),
            "Prior_purchases": rng.integers(2, 10, size=n),
            "Product_importance": rng.choice(["low", "medium", "high"], size=n),
            "Gender": rng.choice(["F", "M"], size=n),
            "Discount_offered": discount,
            "Weight_in_gms": weight,
            "Reached.on.Time_Y.N": late,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DATA_PATH)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.out.exists() and not args.force:
        print(f"Fichier déjà présent : {args.out}")
        return
    args.out.parent.mkdir(parents=True, exist_ok=True)
    make_dataset().to_csv(args.out, index=False)
    print(f"Dataset généré : {args.out}")


if __name__ == "__main__":
    main()