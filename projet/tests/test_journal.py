import json

from fastapi.testclient import TestClient

from delivai.api.main import create_app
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


def _preparer(tmp_path, monkeypatch):
    models_dir = tmp_path / "models"
    train_main(models_dir=models_dir, model_name="logreg")
    journal = tmp_path / "journal"
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(models_dir))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-key")
    monkeypatch.setenv("DELIVAI_JOURNAL_DIR", str(journal))
    return journal


def test_prediction_survit_au_redemarrage(tmp_path, monkeypatch):
    journal = _preparer(tmp_path, monkeypatch)
    with TestClient(create_app()) as client:
        cree = client.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
        assert cree.status_code == 200

    with TestClient(create_app()) as client:
        relu = client.get("/v1/predictions", headers=HEADERS)
        assert relu.status_code == 200
        lignes = relu.json()["estimations"]
        assert len(lignes) == 1
        assert lignes[0]["commande"]["poids_g"] == 500
        assert lignes[0]["nature"] == "estimation"
        assert "test-key" not in json.dumps(lignes)
        assert (journal / "predictions.jsonl").exists()


def test_filtre_alerte_separe_les_estimations(tmp_path, monkeypatch):
    _preparer(tmp_path, monkeypatch)
    with TestClient(create_app()) as client:
        client.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
        toutes = client.get("/v1/predictions", headers=HEADERS).json()["estimations"]
        assert len(toutes) == 1
        marque = toutes[0]["is_late"]
        filtrees = client.get(
            "/v1/predictions",
            params={"alerte": str(marque).lower()},
            headers=HEADERS,
        ).json()["estimations"]
        autres = client.get(
            "/v1/predictions",
            params={"alerte": str(not marque).lower()},
            headers=HEADERS,
        ).json()["estimations"]
        assert len(filtrees) == 1
        assert autres == []


def test_statut_reel_enregistre_apres_livraison(tmp_path, monkeypatch):
    _preparer(tmp_path, monkeypatch)
    with TestClient(create_app()) as client:
        client.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
        ligne = client.get("/v1/predictions", headers=HEADERS).json()["estimations"][0]
        assert ligne["statut_reel"] is None
        inconnu = client.post(
            "/v1/predictions/identifiant-inconnu/statut",
            json={"retard": 1},
            headers=HEADERS,
        )
        assert inconnu.status_code == 404
        enregistre = client.post(
            f"/v1/predictions/{ligne['id']}/statut",
            json={"retard": 1},
            headers=HEADERS,
        )
        assert enregistre.status_code == 200
        assert enregistre.json()["statut_reel"] == 1
        relu = client.get("/v1/predictions", headers=HEADERS).json()["estimations"][0]
        assert relu["statut_reel"] == 1
        assert relu["is_late"] == ligne["is_late"]


def test_refus_401_journalise_sans_la_cle(tmp_path, monkeypatch):
    journal = _preparer(tmp_path, monkeypatch)
    with TestClient(create_app()) as client:
        refus = client.post(
            "/v1/predict",
            json=VALID_SHIPMENT,
            headers={"X-API-Key": "mauvaise-cle"},
        )
        assert refus.status_code == 401

    texte = (journal / "acces.jsonl").read_text(encoding="utf-8")
    assert "mauvaise-cle" not in texte
    assert "test-key" not in texte
    assert "X-API-Key" not in texte
    lignes = [json.loads(ligne) for ligne in texte.splitlines() if ligne.strip()]
    assert any(ligne["statut"] == 401 and ligne["route"] == "/v1/predict" for ligne in lignes)
    assert all("cle" not in ligne for ligne in lignes)
