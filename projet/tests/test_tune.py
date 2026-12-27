import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from delivai.tune import GRID, curve, known


def test_known_excludes_unfinished_promised_day():
    dates = pd.Series(pd.to_datetime(["2020-01-01 14:00", "2020-01-02 01:00"]))
    assert known(dates, pd.Series([1, 1]), pd.Timestamp("2020-01-03")).tolist() == [
        True,
        False,
    ]


def test_threshold_curve_includes_ties():
    y = np.array([1, 0, 1, 0])
    scores = np.array([0.5, 0.5, 0.9, 0.1])
    np.testing.assert_allclose(
        curve(y, scores), [f1_score(y, scores >= t) for t in GRID]
    )
