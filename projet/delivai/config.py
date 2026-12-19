from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "livraisons.csv"
MODELS_DIR = ROOT / "models"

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