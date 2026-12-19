"""Tests de l'interface DelivAI repensée et de la route /v1/session.

Aucun test n'appelle Ollama ni le réseau : les appels HTTP de l'interface sont
remplacés en patchant les méthodes de ``DelivaiClient``.
"""

import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import delivai.config as cfg
from delivai.api import main as api_main
from delivai.api.schemas import ShipmentReading
from delivai.client import APIError, DelivaiClient
from delivai.rag.answer import PAS_TROUVE

APP = str(cfg.ROOT / "ui" / "app.py")
HEALTH_OK = {"status": "ok", "model_loaded": True, "index_loaded": True}


@pytest.fixture
def api_down(monkeypatch):
    """Sondes /health et /stats en échec immédiat (API arrêtée)."""

    def _down(self):
        raise httpx.ConnectError("API arrêtée")

    monkeypatch.setattr(DelivaiClient, "health", _down)
    monkeypatch.setattr(DelivaiClient, "stats", _down)


@pytest.fixture
def api_up(monkeypatch):
    monkeypatch.setattr(DelivaiClient, "health", lambda self: HEALTH_OK)
    monkeypatch.setattr(
        DelivaiClient,
        "stats",
        lambda self: {"requests": 3, "errors": 1, "mean_latency_ms": 4.2, "by_status": {"200": 2, "401": 1}},
    )


def _app(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    # URL unique : le cache des sondes d'état n'est pas partagé entre tests.
    at.session_state["api_url"] = f"http://test-{uuid.uuid4().hex}.invalid"
    for key, value in state.items():
        at.session_state[key] = value
    return at


def _button_keys(at: AppTest) -> list[str]:
    return [b.key for b in at.button]


def _button(at: AppTest, label: str):
    return next(b for b in at.button if b.label == label)


# --- API : route /v1/session --------------------------------------------------------
def test_route_session_renvoie_le_role(tmp_path, monkeypatch):
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path / "vide"))
    monkeypatch.setenv("DELIVAI_INDEX_DIR", str(tmp_path / "vide"))
    monkeypatch.setenv("DELIVAI_API_KEY", "op-key")
    monkeypatch.setenv("DELIVAI_ADMIN_KEY", "admin-key")

    with TestClient(api_main.create_app()) as tc:
        assert tc.get("/v1/session", headers={"X-API-Key": "op-key"}).json()["role"] == "operateur"
        assert tc.get("/v1/session", headers={"X-API-Key": "admin-key"}).json()["role"] == "admin"
        assert tc.get("/v1/session").status_code == 401
        assert tc.get("/v1/session", headers={"X-API-Key": "fausse"}).status_code == 401

        op = DelivaiClient(api_key="op-key", http=tc)
        assert op.session()["role"] == "operateur"
        assert op.health()["status"] == "ok"
        # La réindexation reste refusée à un opérateur (403 avant tout appel Ollama).
        with pytest.raises(APIError) as exc:
            op.reindex()
        assert exc.value.status_code == 403


# --- Interface : navigation et rôles ------------------------------------------------------
@pytest.mark.parametrize("page", ["overview", "data", "predict", "assistant"])
def test_ui_pages_sans_connexion(api_down, page):
    at = _app(page=page).run()
    assert not at.exception
    labels = [b.label for b in at.button]
    # Sans clé valide, ni formulaire de prédiction ni suggestions de l'assistant.
    assert "Analyser la livraison" not in labels
    assert not any(k.startswith("sugg_") for k in _button_keys(at))
    assert "nav_admin" not in _button_keys(at)


def test_ui_operateur_sans_acces_administration(api_up):
    at = _app(role="operateur", api_key="k", page="admin").run()
    assert not at.exception
    assert at.session_state["page"] == "overview"
    assert "nav_admin" not in _button_keys(at)


def test_ui_administrateur_voit_administration(api_up):
    at = _app(role="admin", api_key="k", page="admin").run()
    assert not at.exception
    assert "nav_admin" in _button_keys(at)
    assert "open_reindex" in _button_keys(at)


def test_ui_connexion_role_verifie_par_le_serveur(api_up, monkeypatch):
    monkeypatch.setattr(DelivaiClient, "session", lambda self: {"role": "admin", "version": "0.1.0"})
    at = _app().run()
    at.sidebar.text_input[0].input("cle-admin")
    _button(at, "Se connecter").click().run()
    assert not at.exception
    assert at.session_state["role"] == "admin"
    assert "nav_admin" in _button_keys(at)


def test_ui_connexion_cle_invalide(api_up, monkeypatch):
    def _refus(self):
        raise APIError(401, "Clé API absente ou invalide")

    monkeypatch.setattr(DelivaiClient, "session", _refus)
    at = _app().run()
    at.sidebar.text_input[0].input("mauvaise")
    _button(at, "Se connecter").click().run()
    assert not at.exception
    assert at.session_state["role"] is None
    assert any("Clé API invalide" in e.value for e in at.error)


# --- Interface : prédiction ------------------------------------------------------------------
def test_ui_prediction_envoie_un_releve_valide(api_up, monkeypatch):
    envoyes: list[dict] = []

    def _predict(self, shipment):
        envoyes.append(shipment)
        return {"late_probability": 0.82, "is_late": True, "threshold": 0.5}

    monkeypatch.setattr(DelivaiClient, "predict", _predict)
    at = _app(role="operateur", api_key="k", page="predict").run()
    _button(at, "Analyser la livraison").click().run()

    assert not at.exception
    assert len(envoyes) == 1
    ShipmentReading(**envoyes[0])  # le relevé respecte exactement le schéma de l'API
    last = at.session_state["last_prediction"]
    assert last["result"]["is_late"] is True
    assert "to_assistant" in _button_keys(at)


# --- Interface : assistant -------------------------------------------------------------------
def test_ui_assistant_affiche_reponse_et_sources(api_up, monkeypatch):
    monkeypatch.setattr(
        DelivaiClient,
        "ask",
        lambda self, q: {"reponse": "Délai standard de 24 heures.", "sources": ["procedure_retards.md"]},
    )
    at = _app(role="operateur", api_key="k", page="assistant",
              pending_question="Quel délai pour Flight ?").run()
    assert not at.exception
    chat = at.session_state["chat"]
    assert [m["role"] for m in chat] == ["user", "assistant"]
    assert chat[1]["sources"] == ["procedure_retards.md"]


def test_ui_assistant_sans_source_fiable(api_up, monkeypatch):
    monkeypatch.setattr(DelivaiClient, "ask", lambda self, q: {"reponse": PAS_TROUVE, "sources": []})
    at = _app(role="operateur", api_key="k", page="assistant",
              pending_question="Pénalités contractuelles ?").run()
    assert not at.exception
    assert at.session_state["chat"][1]["sources"] == []
