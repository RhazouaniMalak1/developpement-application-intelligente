import pytest
from fastapi.testclient import TestClient

from delivai.api.main import create_app
from delivai.train import main as train_main

HEADERS = {"X-API-Key": "test-op-key"}
VALID_SHIPMENT = {
    "Warehouse_block": "D",
    "Mode_of_Shipment": "Flight",
    "Customer_care_calls": 3,
    "Customer_rating": 4,
    "Cost_of_the_Product": 200.0,
    "Prior_purchases": 3,
    "Product_importance": "medium",
    "Gender": "F",
    "Discount_offered": 15.0,
    "Weight_in_gms": 2500.0,
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    train_main(models_dir=tmp_path)
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")
    monkeypatch.setenv("DELIVAI_ADMIN_KEY", "test-admin-key")
    monkeypatch.setenv("DELIVAI_CORS_ORIGINS", "http://localhost:5500")
    app = create_app()
    with TestClient(app) as c:
        yield c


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
    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")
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
        {k: v for k, v in VALID_SHIPMENT.items() if k != "Weight_in_gms"},
        422,
    ),
    (
        "valeur absurde (remise > 100%)",
        "/v1/predict",
        {**VALID_SHIPMENT, "Discount_offered": 150.0},
        422,
    ),
    (
        "texte au lieu d'un nombre",
        "/v1/predict",
        {**VALID_SHIPMENT, "Weight_in_gms": "lourd"},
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