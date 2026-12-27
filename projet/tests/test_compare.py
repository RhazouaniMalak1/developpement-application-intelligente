import numpy as np
from sklearn.metrics import f1_score

from delivai.compare import threshold


def test_threshold_maximise_f1_avec_scores_identiques():
    y = np.array([0, 1, 0, 1, 1])
    scores = np.array([0.1, 0.31, 0.31, 0.67, 0.92])
    selected = threshold(y, scores)
    assert f1_score(y, scores >= selected) == max(
        f1_score(y, scores >= t) for t in scores
    )
