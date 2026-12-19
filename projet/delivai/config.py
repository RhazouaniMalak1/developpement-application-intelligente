from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "livraisons.csv"
MODELS_DIR = ROOT / "models"
CORPUS_DIR = ROOT / "corpus"
INDEX_DIR = ROOT / "index"
LOGS_DIR = ROOT / "logs"

TARGET = "Reached.on.Time_Y.N"
DROP_COLUMNS = ["ID"]
TASK = "classification"
MAIN_METRIC = "f1_macro"

SPLIT = "random"  # "random" ou "chronologique"
TIME_COLUMN = None
TEXT_COLUMN = None

TEST_SIZE = 0.2
SEED = 42
THRESHOLD = 0.5


class Settings(BaseSettings):
    """Paramètres lus depuis l'environnement ou le fichier .env."""

    model_config = SettingsConfigDict(env_prefix="DELIVAI_", extra="ignore")

    api_key: str | None = None
    admin_key: str | None = None
    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    models_dir: Path = MODELS_DIR
    corpus_dir: Path = CORPUS_DIR
    index_dir: Path = INDEX_DIR
    logs_dir: Path = LOGS_DIR

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def get_settings() -> Settings:
    return Settings()