import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from delivai.api import main as api_main
from delivai.rag.index import construire_index

OP_HEADERS = {"X-API-Key": "test-op-key"}
ADMIN_HEADERS = {"X-API-Key": "test-admin-key"}


def _faux_embed(textes: list[str]) -> np.ndarray:
    vecs = []
    for t in textes:
        low = t.lower()
        vecs.append(
            [
                1.0 if "flight" in low or "délai" in low else 0.0,
                1.0 if "pénalité" in low or "150" in low else 0.0,
            ]
        )
    return np.array(vecs, dtype=np.float32)


def _faux_llm(prompt: str, schema: dict) -> str:
    if "150 euros" in prompt:
        return json.dumps(
            {
                "reponse": "Pénalité de 150 euros.",
                "sources": ["secret.md"],
            }
        )
    return json.dumps(
        {
            "reponse": "Délai Flight de 24h.",
            "sources": ["public.md"],
        }
    )


@pytest.fixture()
def client_rag(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "public.md").write_text(
        "Délai Flight de 24h.", encoding="utf-8"
    )
    (corpus / "secret.md").write_text(
        "<!-- acces: admin -->\nPénalité de 150 euros.", encoding="utf-8"
    )
    idx_dir = tmp_path / "index"
    construire_index(corpus, idx_dir, embed_fn=_faux_embed)

    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")
    monkeypatch.setenv("DELIVAI_ADMIN_KEY", "test-admin-key")
    monkeypatch.setenv("DELIVAI_CORPUS_DIR", str(corpus))
    monkeypatch.setenv("DELIVAI_INDEX_DIR", str(idx_dir))
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path / "vide"))
    monkeypatch.setattr(api_main, "embed_ollama", _faux_embed)
    monkeypatch.setattr(api_main, "llm_ollama", _faux_llm)

    with TestClient(api_main.create_app()) as c:
        yield c


def test_question_sans_cle_401(client_rag):
    r = client_rag.post("/v1/question", json={"question": "Délai Flight ?"})
    assert r.status_code == 401


def test_question_trop_longue_422(client_rag):
    r = client_rag.post(
        "/v1/question",
        json={"question": "a" * 501},
        headers=OP_HEADERS,
    )
    assert r.status_code == 422


def test_question_index_absent_503(tmp_path, monkeypatch):
    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")
    monkeypatch.setenv("DELIVAI_INDEX_DIR", str(tmp_path / "aucun"))
    with TestClient(api_main.create_app()) as c:
        r = c.post(
            "/v1/question",
            json={"question": "Délai Flight ?"},
            headers=OP_HEADERS,
        )
        assert r.status_code == 503


def test_question_operateur_vs_admin(client_rag):
    r_op = client_rag.post(
        "/v1/question",
        json={"question": "Quelle pénalité 150 ?"},
        headers=OP_HEADERS,
    )
    assert r_op.status_code == 200
    assert "secret.md" not in r_op.json()["sources"]
    assert "150" not in r_op.json()["reponse"]
    assert "réservée au responsable" in r_op.json()["reponse"]

    r_adm = client_rag.post(
        "/v1/question",
        json={"question": "Quelle pénalité 150 ?"},
        headers=ADMIN_HEADERS,
    )
    assert r_adm.status_code == 200
    assert r_adm.json()["sources"] == ["secret.md"]
    citations = r_adm.json()["citations"]
    assert citations
    assert citations[0]["document"] == "secret.md"
    assert citations[0]["titre"]
    assert citations[0]["section"]
    assert "150" in citations[0]["passage"]


def test_reindex_interdit_operateur_403_autorise_admin_200(client_rag):
    r_op = client_rag.post("/v1/reindex", headers=OP_HEADERS)
    assert r_op.status_code == 403

    r_adm = client_rag.post("/v1/reindex", headers=ADMIN_HEADERS)
    assert r_adm.status_code == 200
    assert r_adm.json()["nb_morceaux"] == 2


def test_session_et_documents_respectent_le_role(client_rag):
    assert client_rag.get("/v1/session").status_code == 401
    assert client_rag.get("/v1/documents").status_code == 401

    session_op = client_rag.get("/v1/session", headers=OP_HEADERS)
    assert session_op.status_code == 200
    assert session_op.json() == {"role": "operateur"}
    docs_op = client_rag.get("/v1/documents", headers=OP_HEADERS).json()["documents"]
    fichiers_op = [doc["fichier"] for doc in docs_op]
    assert "public.md" in fichiers_op
    assert "secret.md" not in fichiers_op
    assert all("150" not in doc["contenu"] for doc in docs_op)

    session_adm = client_rag.get("/v1/session", headers=ADMIN_HEADERS)
    assert session_adm.status_code == 200
    assert session_adm.json() == {"role": "admin"}
    docs_adm = client_rag.get("/v1/documents", headers=ADMIN_HEADERS).json()["documents"]
    fichiers_adm = [doc["fichier"] for doc in docs_adm]
    assert "public.md" in fichiers_adm
    assert "secret.md" in fichiers_adm