import numpy as np
import pytest

from delivai.boost import metrics


def test_threshold_and_average_precision():
    result = metrics(np.array([1, 0, 1, 0]), np.array([0.9, 0.7, 0.5, 0.1]))
    assert result == pytest.approx(
        dict(threshold=0.5, precision=2 / 3, recall=1, f1=0.8, average_precision=5 / 6)
    )
