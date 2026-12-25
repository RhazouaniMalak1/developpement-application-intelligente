"""Évalue la récupération documentaire, séparément de la rédaction."""
import json
from pathlib import Path

import numpy as np

from delivai.rag.answer import PRECISER, repondre
from delivai.rag.index import construire_index, chercher

QUESTIONS = json.loads(
    (Path(__file__).with_name("questions_rag.json")).read_text(encoding="utf-8")
)


def _mots(texte: str) -> set[str]:
    normalise = texte.lower()
    for source, cible in (("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("ç", "c")):
        normalise = normalise.replace(source, cible)
    return {mot for mot in normalise.split() if len(mot) > 3}


def _embed(textes: list[str]) -> np.ndarray:
    vecs = np.zeros((len(textes), 128), dtype=np.float32)
    for i, texte in enumerate(textes):
        for mot in _mots(texte):
            vecs[i, hash(mot) % 128] += 1.0
    return vecs


def test_jeu_contient_au_moins_30_questions():
    familles = {question["famille"] for question in QUESTIONS}
    assert len(QUESTIONS) >= 30
    assert {
        "preparation",
        "retards",
        "verification",
        "procedures",
        "admin",
        "multi",
        "sans_reponse",
        "ambigue",
        "suivi",
        "interdit",
    } <= familles


def test_recuperation_sur_le_jeu(tmp_path):
    corpus = Path(__file__).resolve().parents[1] / "corpus"
    idx_dir = tmp_path / "index"
    construire_index(corpus, idx_dir, embed_fn=_embed)
    from delivai.rag.index import charger_index

    index = charger_index(idx_dir)
    assert index is not None
    pertinents = 0
    evalues = 0
    for question in QUESTIONS:
        if question.get("sans_recherche"):
            continue
        evalues += 1
        hits = chercher(
            question.get("contexte", "") + " " + question["question"],
            index,
            embed_fn=_embed,
            role=question["autorise"],
            k=3,
        )
        sources = {hit["source"] for hit in hits}
        attendus = set(question["documents"])
        if question.get("interdit") or not attendus:
            assert "contrats_transporteurs_admin.md" not in sources
            pertinents += 1
            continue
        if sources & attendus:
            pertinents += 1
    assert pertinents / evalues >= 0.7


def test_generation_separee_de_la_recuperation():
    """La rédaction est jugée avec un modèle fictif, pas avec la recherche réelle."""
    chunks = [
        {
            "source": "procedure_retards.md",
            "titre": "Que faire en cas de retard",
            "section": "Que faire si la commande est à vérifier",
            "acces": "tous",
            "texte": "Quand une commande est à vérifier, relisez le délai promis, puis prévenez le client avec la date déjà annoncée.",
        }
    ]
    emb = np.array([[1.0, 0.0]], dtype=np.float32)

    def faux_embed(textes: list[str]) -> np.ndarray:
        return np.array([[1.0, 0.0] for _ in textes], dtype=np.float32)

    def faux_llm(prompt, schema):
        return json.dumps(
            {
                "reponse": "Vérifiez la commande, puis prévenez le client avec la date déjà annoncée.",
                "sources": ["procedure_retards.md"],
            }
        )

    res = repondre(
        "Que dois-je faire si une commande est à vérifier ?",
        (chunks, emb),
        embed_fn=faux_embed,
        llm_fn=faux_llm,
    )
    assert "prévenez le client" in res.reponse
    assert res.sources == ["procedure_retards.md"]
    assert res.citations[0].section == "Que faire si la commande est à vérifier"
    assert res.citations[0].titre == "Que faire en cas de retard"

    def llm_interdit(prompt, schema):
        raise AssertionError("une question ambiguë ne doit pas être rédigée")

    flou = repondre("et ensuite ?", (chunks, emb), embed_fn=faux_embed, llm_fn=llm_interdit)
    assert flou.reponse == PRECISER
    assert flou.citations == []
