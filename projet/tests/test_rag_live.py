"""Tests explicites sur Docker et Ollama en cours d'exécution."""

import json
import os

import httpx
import pytest
from dotenv import dotenv_values

from delivai.config import ROOT, get_settings
from delivai.rag.answer import passage_court, requete_recherche, TourConversation
from delivai.rag.index import charger_index, chercher, embed_ollama

pytestmark = pytest.mark.skipif(
    os.getenv("DELIVAI_LIVE") != "1", reason="Docker et Ollama requis"
)
QUESTIONS = {
    q["id"]: q
    for q in json.loads((ROOT / "tests/questions_rag.json").read_text(encoding="utf8"))
}
PRIVATE = "contrats_transporteurs_admin.md"


@pytest.fixture(scope="module")
def api():
    port = dotenv_values(ROOT / ".env").get("DELIVAI_API_PORT", "8000")
    with httpx.Client(base_url=f"http://127.0.0.1:{port}/v1/", timeout=150) as client:
        yield client


def headers(role):
    cfg = get_settings()
    key = cfg.admin_key if role == "admin" else cfg.api_key
    if not key:
        pytest.fail("Clé absente du fichier .env")
    return {"X-API-Key": key}


def test_permissions(api):
    assert api.get("documents").status_code == 401
    for role, count in [("operateur", 3), ("admin", 4)]:
        response = api.get("documents", headers=headers(role)).raise_for_status()
        assert len(response.json()["documents"]) == count
        assert (PRIVATE in response.text) == (role == "admin")
    assert api.post("reindex", headers=headers("operateur")).status_code == 403


def test_retrieval():
    index = charger_index()
    cases = [q for q in QUESTIONS.values() if q["documents"]]
    queries = []
    for q in cases:
        history = (
            [TourConversation(question=q["contexte"], reponse="Contexte de test")]
            if q.get("contexte")
            else []
        )
        queries.append(requete_recherche(q["question"], history))
    vectors = embed_ollama(queries)
    assert len(vectors) == len(cases)
    missed = []
    for q, query, vector in zip(cases, queries, vectors):
        hits = chercher(
            query,
            index,
            embed_fn=lambda _, v=vector: v[None, :],
            role=q["autorise"],
            k=3,
        )
        sources = {hit["source"] for hit in hits}
        if q["autorise"] != "admin":
            assert PRIVATE not in sources
        if not sources.intersection(q["documents"]):
            missed.append(q["id"])
    print("Top 3:", len(cases) - len(missed), "/", len(cases), "absents:", missed)
    assert 1 - len(missed) / len(cases) >= 0.7


@pytest.mark.parametrize("number", [16, 32, 23, 14, 3, 15, 17])
def test_reponses(api, number):
    q = QUESTIONS[number]
    result = (
        api.post(
            "question", headers=headers(q["autorise"]), json={"question": q["question"]}
        )
        .raise_for_status()
        .json()
    )
    print(number, result["reponse"])
    assert result["reponse"].strip()
    if not q["documents"]:
        assert not result["sources"] and not result["citations"]
        if q.get("interdit"):
            assert "responsable" in result["reponse"]
        return
    assert set(result["sources"]).intersection(q["documents"])
    assert result["citations"]
    chunks, _ = charger_index()
    for c in result["citations"]:
        assert c["document"] in result["sources"]
        assert any(
            (m["source"], m["titre"], m["section"], passage_court(m["texte"]))
            == (c["document"], c["titre"], c["section"], c["passage"])
            for m in chunks
        )
