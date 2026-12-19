import json
from pathlib import Path

import joblib
import pandas as pd


class Predictor:
    """Charge le modèle entraîné et prédit le risque de retard."""

    def __init__(self, model: object, info: dict) -> None:
        self.model = model
        self.info = info
        self.threshold = float(info.get("threshold", 0.5))
        self.features: list[str] = info["features"]

    @classmethod
    def load(cls, models_dir: Path) -> "Predictor | None":
        model_path = models_dir / "model.joblib"
        info_path = models_dir / "model_info.json"
        if not model_path.exists() or not info_path.exists():
            return None
        model = joblib.load(model_path)
        info = json.loads(info_path.read_text(encoding="utf-8"))
        return cls(model=model, info=info)

    def predict(self, shipment: dict) -> dict:
        row = pd.DataFrame([{col: shipment[col] for col in self.features}])
        proba = float(self.model.predict_proba(row)[0][1])
        return {
            "late_probability": round(proba, 4),
            "is_late": proba >= self.threshold,
            "threshold": self.threshold,
        }