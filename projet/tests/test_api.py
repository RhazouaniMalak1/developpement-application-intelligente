import pytest
from fastapi.testclient import TestClient

from delivai.api.main import create_app
from delivai.config import FEATURES, MODELS_DIR
from delivai.predict import Predictor
from delivai.train import main as train_main

HEADERS = {"X-API-Key": "test-key"}
VALID_SHIPMENT = {
    "delai_promis_jours": 24,
    "etat_client": "SP",
    "etat_vendeur": "SP",
    "meme_etat": 1,
    "categorie": "housewares",
    "nb_articles": 1,
    "prix_total": 29.99,
    "frais_port": 8.72,
    "poids_g": 500,
    "type_paiement": "credit_card",
    "jour_semaine": "lundi",
}


def test_modele_servi_api_et_python(tmp_path, monkeypatch):
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(MODELS_DIR))
    monkeypatch.setenv("DELIVAI_JOURNAL_DIR", str(tmp_path))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-key")
    predictor = Predictor.load(MODELS_DIR)
    assert predictor is not None
    assert predictor.features == list(predictor.model.feature_names_in_) == FEATURES
    assert predictor.threshold == predictor.info["metrics"]["threshold"]
    with TestClient(create_app()) as api:
        assert api.get("/health").json()["model_loaded"]
        for shipment, alert in [
            (VALID_SHIPMENT, False),
            (dict(VALID_SHIPMENT, delai_promis_jours=3, etat_client="RJ", meme_etat=0), True),
        ]:
            expected = predictor.predict(shipment)
            response = api.post("/v1/predict", json=shipment, headers=HEADERS)
            assert response.status_code == 200
            assert response.json() == expected
            assert expected["is_late"] is alert


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    models_dir = tmp_path_factory.mktemp("models")
    train_main(models_dir=models_dir, model_name="logreg")
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(models_dir))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-key")
    monkeypatch.setenv("DELIVAI_CORS_ORIGINS", "http://localhost:5500")
    app = create_app()
    with TestClient(app) as c:
        yield c
    monkeypatch.undo()


def test_health_est_public(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is True


def test_predict_nominal_200(client):
    r = client.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert 0.0 <= data["late_probability"] <= 1.0
    assert isinstance(data["is_late"], bool)


def test_predict_modele_absent_503(tmp_path, monkeypatch):
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path / "vide"))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-key")
    with TestClient(create_app()) as c:
        r = c.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
        assert r.status_code == 503


def test_securite_sans_cle_et_fausse_cle_401(client):
    r_sans = client.post("/v1/predict", json=VALID_SHIPMENT)
    assert r_sans.status_code == 401
    r_fausse = client.post(
        "/v1/predict", json=VALID_SHIPMENT, headers={"X-API-Key": "mauvaise-cle"}
    )
    assert r_fausse.status_code == 401


CAS_REFUSES = [
    (
        "champ manquant",
        "/v1/predict",
        {k: v for k, v in VALID_SHIPMENT.items() if k != "poids_g"},
        422,
    ),
    (
        "valeur absurde (délai > 365)",
        "/v1/predict",
        {**VALID_SHIPMENT, "delai_promis_jours": 400},
        422,
    ),
    (
        "texte au lieu d'un nombre",
        "/v1/predict",
        {**VALID_SHIPMENT, "poids_g": "lourd"},
        422,
    ),
    (
        "champ en trop",
        "/v1/predict",
        {**VALID_SHIPMENT, "champ_inconnu": 123},
        422,
    ),
    (
        "mauvaise route",
        "/v1/predcit",
        VALID_SHIPMENT,
        404,
    ),
]


@pytest.mark.parametrize("description, url, corps, attendu", CAS_REFUSES)
def test_casser_api(client, description, url, corps, attendu):
    r = client.post(url, json=corps, headers=HEADERS)
    assert r.status_code == attendu


def test_cors_origine_autorisee_et_refusee(client):
    r_ok = client.options(
        "/v1/predict",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r_ok.headers.get("access-control-allow-origin") == "http://localhost:5500"

    r_ko = client.options(
        "/v1/predict",
        headers={
            "Origin": "http://localhost:5501",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in r_ko.headers
