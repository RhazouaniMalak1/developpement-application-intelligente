import hashlib
from pathlib import Path

import mlflow
import mlflow.sklearn
from sklearn.ensemble import HistGradientBoostingClassifier

EXPERIMENT = "delivai"
TRUSTED_TYPES = [
    "numpy.dtype",
    "sklearn.compose._column_transformer._RemainderColsList",
    "sklearn.tree._tree.Tree",
]


def file_md5(path: Path) -> str:
    """Calcule l'empreinte MD5 d'un fichier (identique au reçu DVC)."""
    h = hashlib.md5()
    with path.open("rb") as f:
        for bloc in iter(lambda: f.read(65536), b""):
            h.update(bloc)
    return h.hexdigest()


def log_run(
    model: object,
    params: dict,
    metrics: dict[str, float],
    data_path: Path,
    X_example: object,
    tracking_uri: str | None = None,
) -> str:
    """Enregistre paramètres, data_md5, métriques et modèle dans MLflow."""
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run() as run:
        mlflow.log_params(params)
        mlflow.log_param("data_md5", file_md5(data_path))
        mlflow.log_metrics(metrics)
        trusted = TRUSTED_TYPES.copy()
        # Uniquement pour le classifieur entraîné localement dans ce pipeline.
        estimator = getattr(model, "named_steps", {}).get("modele")
        if isinstance(estimator, HistGradientBoostingClassifier):
            trusted.append("sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor")
        mlflow.sklearn.log_model(
            model,
            name="model",
            input_example=X_example,
            skops_trusted_types=trusted,
        )
        return run.info.run_id
