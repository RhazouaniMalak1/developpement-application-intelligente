import argparse

from delivai.config import get_settings
from delivai.predict import Predictor


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prédire un retard de livraison depuis le terminal (sans API)."
    )
    parser.add_argument("--warehouse", default="D", choices=["A", "B", "C", "D", "F"])
    parser.add_argument("--mode", default="Flight", choices=["Flight", "Ship", "Road"])
    parser.add_argument("--calls", type=int, default=3)
    parser.add_argument("--rating", type=int, default=4)
    parser.add_argument("--cost", type=float, default=200.0)
    parser.add_argument("--prior", type=int, default=3)
    parser.add_argument("--importance", default="medium", choices=["low", "medium", "high"])
    parser.add_argument("--gender", default="F", choices=["F", "M"])
    parser.add_argument("--discount", type=float, default=15.0)
    parser.add_argument("--weight", type=float, default=2500.0)
    args = parser.parse_args()

    settings = get_settings()
    predictor = Predictor.load(settings.models_dir)
    if predictor is None:
        raise SystemExit(
            f"Modèle introuvable dans {settings.models_dir}. "
            "Lancez python -m delivai.train ou définissez DELIVAI_MODELS_DIR."
        )

    shipment = {
        "Warehouse_block": args.warehouse,
        "Mode_of_Shipment": args.mode,
        "Customer_care_calls": args.calls,
        "Customer_rating": args.rating,
        "Cost_of_the_Product": args.cost,
        "Prior_purchases": args.prior,
        "Product_importance": args.importance,
        "Gender": args.gender,
        "Discount_offered": args.discount,
        "Weight_in_gms": args.weight,
    }
    res = predictor.predict(shipment)
    pct = round(res["late_probability"] * 100)
    etat = "RETARD PROBABLE" if res["is_late"] else "À L'HEURE"
    print(f"Probabilité de retard : {pct} % ({etat})")


if __name__ == "__main__":
    main()