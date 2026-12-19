"""Libellés français des variables et modalités (affichage uniquement).

Les valeurs envoyées à l'API restent les codes attendus par le schéma Pydantic
``ShipmentReading`` (``Flight``, ``low``, ``F``…).
"""

FEATURE_LABELS = {
    "Warehouse_block": "Bloc d'entrepôt",
    "Mode_of_Shipment": "Mode de transport",
    "Customer_care_calls": "Appels au service client",
    "Customer_rating": "Note du client",
    "Cost_of_the_Product": "Coût du produit",
    "Prior_purchases": "Achats précédents",
    "Product_importance": "Importance du produit",
    "Gender": "Genre du client",
    "Discount_offered": "Remise accordée (%)",
    "Weight_in_gms": "Poids du colis (g)",
}

# Variables numériques explorables (identiques à la version précédente de l'UI).
NUM_FEATURES = [
    "Discount_offered",
    "Weight_in_gms",
    "Cost_of_the_Product",
    "Customer_care_calls",
    "Prior_purchases",
    "Customer_rating",
]

CAT_FEATURES = ["Mode_of_Shipment", "Warehouse_block", "Product_importance", "Gender"]

MODE_LABELS = {"Flight": "Aérien", "Road": "Routier", "Ship": "Maritime"}
IMPORTANCE_LABELS = {"low": "Faible", "medium": "Moyenne", "high": "Élevée"}
GENDER_LABELS = {"F": "Femme", "M": "Homme"}
WAREHOUSE_LABELS = {b: f"Bloc {b}" for b in ["A", "B", "C", "D", "F"]}

CATEGORY_LABELS = {
    "Mode_of_Shipment": MODE_LABELS,
    "Warehouse_block": WAREHOUSE_LABELS,
    "Product_importance": IMPORTANCE_LABELS,
    "Gender": GENDER_LABELS,
}


def display_value(feature: str, value: object) -> str:
    """Valeur lisible d'une variable pour les récapitulatifs."""
    mapping = CATEGORY_LABELS.get(feature)
    if mapping:
        return mapping.get(str(value), str(value))
    if feature == "Customer_rating":
        return f"{int(value)} / 5"
    if feature == "Discount_offered":
        return f"{float(value):g}".replace(".", ",") + "\u202f%"
    if feature == "Weight_in_gms":
        return f"{int(round(float(value))):,}".replace(",", "\u202f") + "\u202fg"
    if feature == "Cost_of_the_Product":
        return f"{float(value):,.2f}".replace(",", "\u202f").replace(".", ",")
    return str(value)
