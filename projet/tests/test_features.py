import numpy as np
import pandas as pd

from delivai.features import history


def test_history_excludes_unresolved_orders_and_other_sellers():
    df = pd.DataFrame(
        {
            "achat": pd.to_datetime(
                ["2020-01-01", "2020-01-01", "2020-01-02", "2020-01-04"]
            ),
            "seller": ["a", "b", "a", "a"],
            "delai_promis_jours": [1, 1, 5, 2],
            "retard": [1, 0, 0, 1],
        }
    )
    past = history(df, "seller")
    np.testing.assert_allclose(past.seller_volume, [0, 0, 0, np.log(2)])
    assert past.seller_rate.iloc[-1] == 2 / 16
    df.loc[2:, "retard"] = [1, 0]
    pd.testing.assert_frame_equal(past, history(df, "seller"))
