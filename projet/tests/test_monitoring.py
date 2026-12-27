import math
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from delivai.api.main import create_app
from delivai.config import FEATURES, MODELS_DIR
from delivai.monitoring import drift, reference, summary, monitor
from delivai.predict import Predictor


def test_shap_monitoring_et_droits(monkeypatch, tmp_path):
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(MODELS_DIR))
    monkeypatch.setenv("DELIVAI_JOURNAL_DIR", str(tmp_path))
    monkeypatch.setenv("DELIVAI_API_KEY", "op")
    monkeypatch.setenv("DELIVAI_ADMIN_KEY", "chef")
    predictor = Predictor.load(MODELS_DIR)
    op = {"X-API-Key": "op"}
    admin = {"X-API-Key": "chef"}
    with TestClient(create_app()) as api:
        assert api.get("/v1/monitoring", headers=op).status_code == 403
        assert (
            api.get("/v1/monitoring", headers=admin, params={"days": -1}).status_code
            == 422
        )
        for client, days in [("SP", 24), ("RJ", 3)]:
            s = dict(
                delai_promis_jours=days,
                etat_client=client,
                etat_vendeur="SP",
                meme_etat=int(client == "SP"),
                categorie="housewares",
                nb_articles=1,
                prix_total=29.99,
                frais_port=8.72,
                poids_g=500,
                type_paiement="credit_card",
                jour_semaine="lundi",
            )
            assert api.post("/v1/explain", json=s).status_code == 401
            res = api.post("/v1/explain", json=s, headers=op).raise_for_status().json()
            assert set(res["contributions"]) == set(FEATURES)
            logit = res["base_logit"] + sum(res["contributions"].values())
            prob = predictor.model.predict_proba(pd.DataFrame([s]))[0, 1]
            assert 1 / (1 + math.exp(-logit)) == pytest.approx(prob, abs=1e-10)
        assert api.get("/v1/monitoring", headers=admin).json()["n"] == 0
        api.post("/v1/predict", json=s, headers=op).raise_for_status()
        d = api.get("/v1/monitoring", headers=admin).raise_for_status().json()
        assert d["n"] == 1 and d["labeled"] == 0 and d["f1"] is None
        assert all(v["alert"] is None for v in d["drift"])
        history = (
            api.get("/v1/monitoring?source=olist", headers=admin)
            .raise_for_status()
            .json()
        )
        assert history["n"] == 19294 and history["reference_size"] == 61741
        assert round(history["f1"], 4) == predictor.info["metrics_test"]["f1"]


def test_derive_distribution_et_modalite_inconnue():
    ref = reference()[0].head(500)
    assert all(d["distance"] == 0 and not d["alert"] for d in drift(ref, ref))
    changed = ref.assign(categorie="nouvelle", prix_total=100000.0)
    d = {r["feature"]: r for r in drift(ref, changed)}
    assert d["categorie"]["distance"] == pytest.approx(1)
    assert d["categorie"]["alert"] and d["prix_total"]["alert"]
    assert not d["etat_client"]["alert"]


def test_statuts_inconnus_et_periode():
    frame = pd.DataFrame(
        dict(is_late=[True, True, False, False, True], statut_reel=[1, 0, 1, 0, None])
    )
    s = summary(frame)
    assert s["alerts"] == 3 and s["labeled"] == 4
    assert s["precision"] == s["recall"] == s["f1"] == 0.5
    assert monitor([{"date": "2001-01-01T00:00:00Z"}], 7)["n"] == 0
