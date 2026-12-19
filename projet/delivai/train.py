import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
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
    DATA_PATH,
    MAIN_METRIC,
    MODELS_DIR,
    SEED,
    TARGET,
    TASK,
    THRESHOLD,
)
from delivai.data import load_data, split
from delivai.models import candidates
from delivai.tracking import log_run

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


def evaluate(
    model: object,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    threshold: float = THRESHOLD,
) -> dict[str, float]:
    """Évalue un modèle sur X_test et renvoie les métriques en float Python."""
    if TASK == "regression":
        y_pred = model.predict(X_test)
        return {
            "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
            "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
            "r2": round(float(r2_score(y_test, y_pred)), 4),
        }

    if hasattr(model, "predict_proba"):
        probas = model.predict_proba(X_test)[:, 1]
        y_pred = (probas >= threshold).astype(int)
    else:
        y_pred = model.predict(X_test)

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "f1_macro": round(
            float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4
        ),
    }


def main(
    models_dir: Path = MODELS_DIR,
    model_name: str = "all",
    threshold: float = THRESHOLD,
    max_depth: int = 10,
    track: bool = False,
) -> pd.DataFrame:
    """Entraîne, compare les modèles sur le test et sauvegarde le meilleur."""
    df = load_data()
    X_train, X_test, y_train, y_test = split(df)

    all_cands = candidates()
    if model_name == "random_forest":
        all_cands["random_forest"] = RandomForestClassifier(
            n_estimators=200,
            max_depth=max_depth,
            random_state=SEED,
        )

    selection = (
        all_cands if model_name == "all" else {model_name: all_cands[model_name]}
    )

    results: dict[str, dict[str, float]] = {}
    trained_pipelines: dict[str, Pipeline] = {}

    for name, estimator in selection.items():
        pipe = Pipeline(
            steps=[
                ("preparation", build_preprocessing(X_train)),
                ("modele", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        results[name] = evaluate(pipe, X_test, y_test, threshold=threshold)
        trained_pipelines[name] = pipe

    table = pd.DataFrame(results).T
    print("\n=== Comparaison des modèles sur le jeu de test ===")
    print(table.to_string())

    if HIGHER_IS_BETTER[MAIN_METRIC]:
        best_name = str(table[MAIN_METRIC].idxmax())
    else:
        best_name = str(table[MAIN_METRIC].idxmin())

    best_model = trained_pipelines[best_name]
    print(
        f"\nMeilleur modèle ({MAIN_METRIC}) : {best_name} "
        f"({table.loc[best_name, MAIN_METRIC]})"
    )

    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, models_dir / "model.joblib")

    info = {
        "model_name": best_name,
        "task": TASK,
        "target": TARGET,
        "main_metric": MAIN_METRIC,
        "threshold": threshold,
        "features": X_train.columns.tolist(),
        "metrics": results[best_name],
        "sklearn_version": sklearn.__version__,
    }
    (models_dir / "model_info.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    if track:
        params = {
            "model": best_name,
            "threshold": threshold,
            "max_depth": max_depth if best_name == "random_forest" else "default",
            "n_train": len(X_train),
        }
        run_id = log_run(
            model=best_model,
            params=params,
            metrics=results[best_name],
            data_path=DATA_PATH,
            X_example=X_train.head(5),
        )
        print(f"Run MLflow : {run_id}")

    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Entraînement DelivAI")
    parser.add_argument(
        "--model",
        default="all",
        choices=["all", "logreg", "random_forest", "hist_gradient_boosting"],
    )
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    parser.add_argument("--max-depth", type=int, default=10)
    parser.add_argument("--track", action="store_true")
    cli_args = parser.parse_args()
    main(
        model_name=cli_args.model,
        threshold=cli_args.threshold,
        max_depth=cli_args.max_depth,
        track=cli_args.track,
    )