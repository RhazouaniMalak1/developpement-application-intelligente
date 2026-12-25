from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from delivai.referentiel import CATEGORIES, ETATS, JOURS, PAIEMENTS

Etat = Literal[*ETATS]
Jour = Literal[*JOURS]
Paiement = Literal[*PAIEMENTS]


class ShipmentReading(BaseModel):
    """Commande Olist telle qu'elle est connue au moment de l'achat."""

    model_config = ConfigDict(extra="forbid")

    delai_promis_jours: int = Field(ge=1, le=365, description="Délai annoncé, en jours")
    etat_client: Etat = Field(description="État brésilien de destination")
    etat_vendeur: Etat = Field(description="État brésilien d'expédition")
    meme_etat: int = Field(ge=0, le=1, description="1 si client et vendeur sont dans le même État")
    categorie: str = Field(description="Catégorie du produit principal")
    nb_articles: int = Field(ge=1, le=100, description="Nombre d'articles")
    prix_total: float = Field(ge=0, le=50000, description="Montant des articles, en réais")
    frais_port: float = Field(ge=0, le=2000, description="Frais de port, en réais")
    poids_g: float = Field(ge=0, le=200000, description="Poids total, en grammes")
    type_paiement: Paiement = Field(description="Moyen de paiement principal")
    jour_semaine: Jour = Field(description="Jour de la commande")

    @field_validator("categorie")
    @classmethod
    def categorie_connue(cls, valeur: str) -> str:
        if valeur not in CATEGORIES:
            raise ValueError("catégorie inconnue")
        return valeur


class PredictionOut(BaseModel):
    """Réponse de prédiction de retard."""

    late_probability: float
    is_late: bool
    threshold: float


class TourConversationIn(BaseModel):
    """Un échange déjà affiché, renvoyé pour comprendre une question de suivi."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=500)
    reponse: str = Field(min_length=1, max_length=4000)


class QuestionIn(BaseModel):
    """Question envoyée à l'assistant RAG, limitée à 500 caractères."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=2,
        max_length=500,
        description="Question posée à l'assistant logistique",
    )
    historique: list[TourConversationIn] = Field(default_factory=list, max_length=6)


class CitationOut(BaseModel):
    """Passage réellement récupéré et cité dans la réponse."""

    document: str
    titre: str
    section: str
    passage: str


class QuestionOut(BaseModel):
    """Réponse de l'assistant RAG avec les documents cités."""

    reponse: str
    sources: list[str]
    citations: list[CitationOut] = Field(default_factory=list)


class ReindexOut(BaseModel):
    """Résultat d'une réindexation du corpus."""

    nb_morceaux: int
    phrases_retirees: list[str]


class HealthOut(BaseModel):
    status: str
    model_loaded: bool
    index_loaded: bool


class EstimationOut(BaseModel):
    """Une estimation enregistrée. Ce n'est pas le retard réellement observé."""

    id: str
    date: str
    role: str
    nature: str
    commande: dict
    late_probability: float
    is_late: bool
    threshold: float
    statut_reel: int | None = None


class StatutReelIn(BaseModel):
    """Retard réellement constaté après la livraison : 1 en retard, 0 à temps."""

    model_config = ConfigDict(extra="forbid")

    retard: int = Field(ge=0, le=1)


class PredictionsOut(BaseModel):
    estimations: list[EstimationOut]


class SessionOut(BaseModel):
    """Rôle associé à la clé, sans renvoyer la clé."""

    role: str


class DocumentOut(BaseModel):
    """Document autorisé pour le rôle de la clé."""

    fichier: str
    titre: str
    acces: str
    contenu: str


class DocumentsOut(BaseModel):
    documents: list[DocumentOut]
