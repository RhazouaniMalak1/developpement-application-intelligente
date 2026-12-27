import pandas as pd
import pytest

from delivai.imbalance import sample


@pytest.mark.parametrize("method", ["under", "smotenc"])
def test_sample(method):
    pytest.importorskip("imblearn")
    x = pd.DataFrame(
        {
            "etat_client": ["SP", "MG"] * 15,
            "etat_vendeur": ["SP"] * 30,
            "meme_etat": [1, 0] * 15,
            "nb_articles": [1, 2, 3] * 10,
            "delai_promis_jours": range(1, 31),
        }
    )
    y = pd.Series([0] * 24 + [1] * 6)
    original = x.copy()
    res, labels = sample(x, y, method, 0.5)
    pd.testing.assert_frame_equal(x, original)
    assert (labels == 0).sum() == 2 * labels.sum()
    assert res.meme_etat.eq(res.etat_client.eq(res.etat_vendeur)).all()
    assert res.nb_articles.isin([1, 2, 3]).all()
