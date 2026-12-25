import argparse

from delivai.config import get_settings
from delivai.predict import Predictor
from delivai.referentiel import ETATS, JOURS, PAIEMENTS


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prédire un retard de livraison depuis le terminal (sans API)."
    )
    parser.add_argument("--delai", type=int, default=24)
    parser.add_argument("--etat-client", default="SP", choices=ETATS)
    parser.add_argument("--etat-vendeur", default="SP", choices=ETATS)
    parser.add_argument("--categorie", default="housewares")
    parser.add_argument("--articles", type=int, default=1)
    parser.add_argument("--prix", type=float, default=29.99)
    parser.add_argument("--frais", type=float, default=8.72)
    parser.add_argument("--poids", type=float, default=500.0)
    parser.add_argument("--paiement", default="credit_card", choices=PAIEMENTS)
    parser.add_argument("--jour", default="lundi", choices=JOURS)
    args = parser.parse_args()

    settings = get_settings()
    predictor = Predictor.load(settings.models_dir)
    if predictor is None:
        raise SystemExit(
            f"Modèle introuvable dans {settings.models_dir}. "
            "Lancez python -m delivai.train ou définissez DELIVAI_MODELS_DIR."
        )

    shipment = {
        "delai_promis_jours": args.delai,
        "etat_client": args.etat_client,
        "etat_vendeur": args.etat_vendeur,
        "meme_etat": int(args.etat_client == args.etat_vendeur),
        "categorie": args.categorie,
        "nb_articles": args.articles,
        "prix_total": args.prix,
        "frais_port": args.frais,
        "poids_g": args.poids,
        "type_paiement": args.paiement,
        "jour_semaine": args.jour,
    }
    res = predictor.predict(shipment)
    pct = round(res["late_probability"] * 100)
    etat = "RETARD PROBABLE" if res["is_late"] else "À L'HEURE"
    print(f"Probabilité de retard : {pct} % ({etat})")


if __name__ == "__main__":
    main()
