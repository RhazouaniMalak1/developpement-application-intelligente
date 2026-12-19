import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from delivai.config import (
    MAIN_METRIC,
    MODELS_DIR,
    TARGET,
    TASK,
    THRESHOLD,
)
from delivai.data import load_data, split
from delivai.models import candidates

HIGHER_IS_BETTER = {
    "accuracy": True,
    "recall": True,
    "precision": True,
    "f1": True,
    "f1_macro": True,
    "r2": True,
    "mae": False,
    "rmse": False,
}


def build_preprocessing(X_train: pd.DataFrame) -> ColumnTransformer:
    """Construit le prétraitement numérique et catégoriel à partir de X_train."""
    num_cols = X_train.select_dtypes(include=["number"]).columns.tolist()
    cat_cols = X_train.select_dtypes(exclude=["number"]).columns.tolist()

    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, num_cols),
            ("cat", cat_pipe, cat_cols),
        ]
    )


def evaluate(model: object, X_test: pd.DataFrame, y_test: pd.Series) -> dict[str, float]:
    """Évalue un modèle sur X_test et renvoie les métriques en float Python."""
    y_pred = model.predict(X_test)

    if TASK == "regression":
        return {
            "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
            "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
            "r2": round(float(r2_score(y_test, y_pred)), 4),
        }

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "f1_macro": round(
            float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4
        ),
    }


def main(models_dir: Path = MODELS_DIR) -> pd.DataFrame:
    """Entraîne, compare les modèles sur le test et sauvegarde le meilleur."""
    df = load_data()
    X_train, X_test, y_train, y_test = split(df)

    results: dict[str, dict[str, float]] = {}
    trained_pipelines: dict[str, Pipeline] = {}

    for name, estimator in candidates().items():
        pipe = Pipeline(
            steps=[
                ("preparation", build_preprocessing(X_train)),
                ("modele", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        results[name] = evaluate(pipe, X_test, y_test)
        trained_pipelines[name] = pipe

    table = pd.DataFrame(results).T
    print("\n=== Comparaison des modèles sur le jeu de test ===")
    print(table.to_string())

    if HIGHER_IS_BETTER[MAIN_METRIC]:
        best_name = str(table[MAIN_METRIC].idxmax())
    else:
        best_name = str(table[MAIN_METRIC].idxmin())

    best_model = trained_pipelines[best_name]
    print(f"\nMeilleur modèle ({MAIN_METRIC}) : {best_name} ({table.loc[best_name, MAIN_METRIC]})")

    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, models_dir / "model.joblib")

    info = {
        "model_name": best_name,
        "task": TASK,
        "target": TARGET,
        "main_metric": MAIN_METRIC,
        "threshold": THRESHOLD,
        "features": X_train.columns.tolist(),
        "metrics": results[best_name],
        "baseline_metrics": results["baseline"],
        "sklearn_version": sklearn.__version__,
    }
    (models_dir / "model_info.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return table


if __name__ == "__main__":
    main()