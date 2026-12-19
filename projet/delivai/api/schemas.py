from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShipmentReading(BaseModel):
    """Caractéristiques d'une commande au moment de l'expédition."""

    model_config = ConfigDict(extra="forbid")

    Warehouse_block: Literal["A", "B", "C", "D", "F"] = Field(
        description="Bloc d'entrepôt d'origine (A, B, C, D ou F)"
    )
    Mode_of_Shipment: Literal["Flight", "Ship", "Road"] = Field(
        description="Mode de transport"
    )
    Customer_care_calls: int = Field(
        ge=0, le=50, description="Nombre d'appels au service client"
    )
    Customer_rating: int = Field(
        ge=1, le=5, description="Note du client (de 1 à 5)"
    )
    Cost_of_the_Product: float = Field(
        gt=0, le=100000, description="Coût du produit"
    )
    Prior_purchases: int = Field(
        ge=0, le=500, description="Nombre d'achats précédents du client"
    )
    Product_importance: Literal["low", "medium", "high"] = Field(
        description="Niveau d'importance du produit"
    )
    Gender: Literal["F", "M"] = Field(
        description="Genre du client (F ou M)"
    )
    Discount_offered: float = Field(
        ge=0, le=100, description="Remise accordée en pourcentage (0 à 100)"
    )
    Weight_in_gms: float = Field(
        gt=0, le=1000000, description="Poids du colis en grammes (max 1 tonne)"
    )


class PredictionOut(BaseModel):
    """Réponse de prédiction de retard."""

    late_probability: float
    is_late: bool
    threshold: float


class QuestionIn(BaseModel):
    """Question envoyée à l'assistant RAG (max 500 caractères)."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=2,
        max_length=500,
        description="Question posée à l'assistant logistique",
    )


class QuestionOut(BaseModel):
    """Réponse de l'assistant RAG avec ses sources."""

    reponse: str
    sources: list[str]


class SessionOut(BaseModel):
    """Rôle associé à la clé API transmise (lecture seule, sans effet de bord)."""

    role: Literal["admin", "operateur"]
    version: str


class ReindexOut(BaseModel):
    """Résultat d'une réindexation du corpus."""

    nb_morceaux: int
    phrases_retirees: list[str]