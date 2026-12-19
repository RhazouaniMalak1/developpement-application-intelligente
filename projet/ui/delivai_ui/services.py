"""Accès aux données et à l'API pour l'interface (aucune logique métier ici).

Toutes les requêtes passent par ``delivai.client.DelivaiClient`` et donc par
l'authentification X-API-Key du backend. Le rôle affiché par l'interface est
celui renvoyé par le serveur (``GET /v1/session``), jamais une déclaration de
l'utilisateur.
"""

import json
import os
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

import delivai.config as cfg
from delivai.client import APIError, DelivaiClient

DEFAULT_API_URL = os.getenv("DELIVAI_API_URL", "http://127.0.0.1:8000")
STATUS_TIMEOUT = 3.0  # s — sondes /health et /stats
WORK_TIMEOUT = 120.0  # s — prédiction et RAG (LLM local potentiellement lent)

ROLE_LABELS = {"admin": "Administrateur", "operateur": "Opérateur"}


# --- État de session -------------------------------------------------------------
def init_state() -> None:
    defaults = {
        "page": "overview",
        "api_url": DEFAULT_API_URL,
        "api_key": "",
        "role": None,
        "api_version": None,
        "chat": [],
        "pending_question": None,
        "last_prediction": None,
        "pred_history": [],
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def go(page: str) -> None:
    """Callback de navigation (boutons du menu et actions rapides)."""
    st.session_state.page = page


def is_connected() -> bool:
    return bool(st.session_state.get("role"))


def is_admin() -> bool:
    return st.session_state.get("role") == "admin"


def disconnect() -> None:
    for k in ("api_key", "role", "api_version"):
        st.session_state[k] = "" if k == "api_key" else None
    st.session_state.chat = []
    st.session_state.last_prediction = None
    st.session_state.pred_history = []
    if st.session_state.page == "admin":
        st.session_state.page = "overview"


def _client(api_key: str = "", timeout: float = WORK_TIMEOUT) -> DelivaiClient:
    return DelivaiClient(
        base_url=st.session_state.api_url, api_key=api_key, timeout=timeout
    )


def authed_client() -> DelivaiClient:
    return _client(st.session_state.api_key)


def connect(api_url: str, api_key: str) -> str | None:
    """Valide la clé auprès de l'API. Renvoie un message d'erreur ou None."""
    api_url = api_url.strip() or DEFAULT_API_URL
    api_key = api_key.strip()
    if not api_key:
        return "Saisissez votre clé API."
    client = DelivaiClient(base_url=api_url, api_key=api_key, timeout=10.0)
    try:
        info = client.session()
    except APIError as exc:
        if exc.status_code == 401:
            return "Clé API invalide. Vérifiez la clé fournie par votre administrateur."
        return f"Connexion refusée par l'API (code {exc.status_code})."
    except httpx.HTTPError:
        return "API injoignable à cette adresse. Le serveur est-il démarré ?"
    finally:
        client.http.close()
    st.session_state.api_url = api_url
    st.session_state.api_key = api_key
    st.session_state.role = info.get("role")
    st.session_state.api_version = info.get("version")
    fetch_health.clear()
    return None


# --- Sondes d'état (sans clé, mises en cache quelques secondes) -------------------
@st.cache_data(ttl=10, show_spinner=False)
def fetch_health(api_url: str) -> dict | None:
    client = DelivaiClient(base_url=api_url, timeout=STATUS_TIMEOUT)
    try:
        return client.health()
    except (APIError, httpx.HTTPError):
        return None
    finally:
        client.http.close()


@st.cache_data(ttl=10, show_spinner=False)
def fetch_stats(api_url: str) -> dict | None:
    client = DelivaiClient(base_url=api_url, timeout=STATUS_TIMEOUT)
    try:
        return client.stats()
    except (APIError, httpx.HTTPError):
        return None
    finally:
        client.http.close()


def health() -> dict | None:
    return fetch_health(st.session_state.api_url)


def system_state() -> tuple[str, str]:
    """(état, libellé) : ok | warn | ko."""
    h = health()
    if h is None:
        return "ko", "API hors ligne"
    if h.get("model_loaded") and h.get("index_loaded"):
        return "ok", "Système opérationnel"
    return "warn", "Service partiel"


def refresh() -> None:
    fetch_health.clear()
    fetch_stats.clear()
    load_journal.clear()


# --- Données locales (jeu de référence, journal, fiche modèle) --------------------
@st.cache_data(show_spinner=False)
def load_dataset(path_str: str) -> pd.DataFrame:
    df = pd.read_csv(path_str, encoding="utf-8-sig")
    return df


def dataset() -> pd.DataFrame | None:
    # cfg.DATA_PATH est lu à l'exécution (les tests le redéfinissent).
    path = cfg.DATA_PATH
    return load_dataset(str(path)) if Path(path).exists() else None


def journal_path() -> Path:
    return cfg.get_settings().logs_dir / "predictions.jsonl"


@st.cache_data(ttl=15, show_spinner=False)
def load_journal(path_str: str) -> pd.DataFrame | None:
    path = Path(path_str)
    if not path.exists():
        return None
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return pd.DataFrame(rows)


def journal() -> pd.DataFrame | None:
    return load_journal(str(journal_path()))


def model_info() -> dict | None:
    path = cfg.get_settings().models_dir / "model_info.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
