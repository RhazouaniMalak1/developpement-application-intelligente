"""Télécharge le jeu public Olist et en fait une table de prédiction.

Source : Brazilian E-Commerce Public Dataset by Olist
https://github.com/olist/work-at-olist-data
Licence : CC BY-NC-SA 4.0

La cible `retard` vaut 1 si le colis est arrivé après la date promise au client.
Les colonnes gardées sont connues au moment de l'achat : la date réelle de
livraison sert seulement à construire la cible, elle n'est pas une variable.
"""
import urllib.request
from pathlib import Path

import pandas as pd

SOURCE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
FICHIERS = (
    "olist_orders_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def telecharger(dossier: Path) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in FICHIERS:
        destination = dossier / nom
        if destination.exists() and destination.stat().st_size > 0:
            print(f"déjà présent : {nom}")
            continue
        print(f"téléchargement : {nom}")
        urllib.request.urlretrieve(f"{SOURCE}/{nom}", destination)


def construire(dossier: Path, *, avec_id: bool = False) -> pd.DataFrame:
    commandes = pd.read_csv(dossier / "olist_orders_dataset.csv")
    clients = pd.read_csv(dossier / "olist_customers_dataset.csv")
    articles = pd.read_csv(dossier / "olist_order_items_dataset.csv")
    paiements = pd.read_csv(dossier / "olist_order_payments_dataset.csv")
    produits = pd.read_csv(dossier / "olist_products_dataset.csv")
    vendeurs = pd.read_csv(dossier / "olist_sellers_dataset.csv")
    traductions = pd.read_csv(dossier / "product_category_name_translation.csv")

    commandes["achat"] = pd.to_datetime(commandes["order_purchase_timestamp"])
    commandes["livraison"] = pd.to_datetime(commandes["order_delivered_customer_date"])
    commandes["promise"] = pd.to_datetime(commandes["order_estimated_delivery_date"])
    livrees = commandes[
        (commandes["order_status"] == "delivered")
        & commandes["livraison"].notna()
        & commandes["promise"].notna()
        & (commandes["promise"] >= commandes["achat"])
    ].copy()

    clients = clients[["customer_id", "customer_state"]]
    vendeurs = vendeurs[["seller_id", "seller_state"]]
    produits = produits.merge(traductions, on="product_category_name", how="left")
    produits["categorie"] = produits["product_category_name_english"].fillna(
        produits["product_category_name"]
    )

    lignes = articles.merge(
        produits[["product_id", "categorie", "product_weight_g"]],
        on="product_id",
        how="left",
    ).merge(vendeurs, on="seller_id", how="left")
    principal = lignes.sort_values("price", ascending=False).drop_duplicates("order_id")
    totaux = lignes.groupby("order_id", as_index=False).agg(
        nb_articles=("order_item_id", "size"),
        prix_total=("price", "sum"),
        frais_port=("freight_value", "sum"),
        poids_g=("product_weight_g", "sum"),
    )
    paiement = (
        paiements.sort_values("payment_value", ascending=False)
        .drop_duplicates("order_id")[["order_id", "payment_type"]]
    )

    table = (
        livrees.merge(clients, on="customer_id", how="left")
        .merge(totaux, on="order_id", how="left")
        .merge(
            principal[["order_id", "categorie", "seller_state"]],
            on="order_id",
            how="left",
        )
        .merge(paiement, on="order_id", how="left")
    )
    table["retard"] = (
        table["livraison"].dt.normalize() > table["promise"].dt.normalize()
    ).astype(int)

    resultat = pd.DataFrame({
        "date_achat": table["achat"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "delai_promis_jours": (table["promise"].dt.normalize() - table["achat"].dt.normalize()).dt.days,
        "etat_client": table["customer_state"],
        "etat_vendeur": table["seller_state"],
        "meme_etat": (table["customer_state"] == table["seller_state"]).astype(int),
        "categorie": table["categorie"].fillna("inconnue"),
        "nb_articles": table["nb_articles"],
        "prix_total": table["prix_total"].round(2),
        "frais_port": table["frais_port"].round(2),
        "poids_g": table["poids_g"],
        "type_paiement": table["payment_type"].fillna("inconnu"),
        "jour_semaine": [JOURS[j] for j in table["achat"].dt.dayofweek],
        "retard": table["retard"],
    })
    if avec_id:
        resultat["order_id"] = table["order_id"]
    return resultat.dropna(subset=["etat_client", "etat_vendeur", "nb_articles"])


def main() -> None:
    racine = Path(__file__).resolve().parent
    brut = racine / "olist"
    telecharger(brut)
    table = construire(brut)
    destination = racine / "livraisons.csv"
    table.to_csv(destination, index=False)
    print(f"{len(table)} commandes livrées écrites dans {destination}")
    print(f"Part de retards : {table['retard'].mean():.1%}")


if __name__ == "__main__":
    main()
