from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from delivai.config import SEED, TASK


def candidates() -> dict[str, object]:
    """Retourne la baseline en premier, puis au moins trois modèles candidats."""
    if TASK == "regression":
        return {
            "baseline": DummyRegressor(strategy="mean"),
        }

    return {
        "baseline": DummyClassifier(strategy="most_frequent"),
        "logreg": LogisticRegression(max_iter=1000, random_state=SEED),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            random_state=SEED,
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_depth=6,
            random_state=SEED,
        ),
    }