from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "livraisons.csv"
MODELS_DIR = ROOT / "models"
CORPUS_DIR = ROOT / "corpus"
INDEX_DIR = ROOT / "index"
JOURNAL_DIR = ROOT / "logs"

TARGET = "retard"
DROP_COLUMNS = ["date_achat"]
FEATURES = [
    "delai_promis_jours",
    "etat_client",
    "etat_vendeur",
    "meme_etat",
    "categorie",
    "nb_articles",
    "prix_total",
    "frais_port",
    "poids_g",
    "type_paiement",
    "jour_semaine",
]
TASK = "classification"
MAIN_METRIC = "f1"

SPLIT = "chronologique"
TIME_COLUMN = "date_achat"
TEXT_COLUMN = None

TEST_SIZE = 0.2
VAL_FRACTION = 0.2
SEED = 42
THRESHOLD = 0.5
SEUILS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)


class Settings(BaseSettings):
    """Paramètres lus depuis l'environnement ou le fichier .env."""

    model_config = SettingsConfigDict(
        env_prefix="DELIVAI_",
        extra="ignore",
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
    )

    api_key: str | None = None
    admin_key: str | None = None
    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    models_dir: Path = MODELS_DIR
    corpus_dir: Path = CORPUS_DIR
    index_dir: Path = INDEX_DIR
    journal_dir: Path = JOURNAL_DIR

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def get_settings() -> Settings:
    return Settings()
