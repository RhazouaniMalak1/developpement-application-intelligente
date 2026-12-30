"""Construit et interroge l'index vectoriel du corpus Markdown de MaintAI."""

import argparse
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np

from maintai.config import get_settings

Embedder = Callable[[list[str]], np.ndarray]


def ollama_embed(textes: list[str]) -> np.ndarray:
    reglages = get_settings()
    reponse = httpx.post(
        f"{reglages.llm_url}/api/embed",
        json={"model": reglages.embed_model, "input": textes},
        timeout=600,
    )
    reponse.raise_for_status()
    return np.asarray(reponse.json()["embeddings"], dtype=np.float32)


def normaliser(vecteurs: np.ndarray) -> np.ndarray:
    """Prépare les vecteurs pour le calcul de la similarité cosinus."""
    normes = np.linalg.norm(vecteurs, axis=1, keepdims=True)
    if np.any(normes == 0):
        raise ValueError("La similarité cosinus est indéfinie pour un vecteur nul")
    return vecteurs / normes


def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Fait glisser une fenêtre de mots jusqu'à la fin du document."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")

    mots = texte.split()
    morceaux = []
    for debut in range(0, len(mots), taille - chevauchement):
        fin = debut + taille
        morceaux.append(" ".join(mots[debut:fin]))
        if fin >= len(mots):
            break
    return morceaux


@dataclass
class Index:
    morceaux: list[dict[str, str]]
    vecteurs: np.ndarray

    def enregistrer(self, dossier: Path) -> None:
        dossier.mkdir(parents=True, exist_ok=True)
        np.save(dossier / "vecteurs.npy", self.vecteurs)
        with (dossier / "morceaux.jsonl").open("w", encoding="utf-8") as fichier:
            for morceau in self.morceaux:
                fichier.write(json.dumps(morceau, ensure_ascii=False) + "\n")

    @classmethod
    def charger(cls, dossier: Path) -> "Index":
        try:
            vecteurs = np.load(dossier / "vecteurs.npy")
            with (dossier / "morceaux.jsonl").open(encoding="utf-8") as fichier:
                morceaux = [json.loads(ligne) for ligne in fichier]
        except FileNotFoundError as erreur:
            raise FileNotFoundError(
                f"Index incomplet dans {dossier}. Lancez python -m maintai.rag.index."
            ) from erreur
        return cls(morceaux, vecteurs)


def construire_index(
    dossier: Path, embed: Embedder, taille: int = 60, chevauchement: int = 15
) -> Index:
    morceaux = []
    for document in sorted(dossier.glob("*.md")):
        texte = document.read_text(encoding="utf-8")
        morceaux.extend(
            {"source": document.name, "texte": passage}
            for passage in decouper(texte, taille, chevauchement)
        )

    if not morceaux:
        raise FileNotFoundError(f"Aucun passage Markdown à indexer dans {dossier}")
    vecteurs = embed([morceau["texte"] for morceau in morceaux])
    return Index(morceaux, normaliser(vecteurs))


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Classe les passages par similarité décroissante et renvoie les k premiers."""
    if k <= 0 or not index.morceaux:
        return []

    vecteur_question = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur_question
    positions = np.argsort(-scores, kind="stable")[:k]
    return [
        {**index.morceaux[position], "score": round(float(scores[position]), 3)}
        for position in positions
    ]


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(prog="python -m maintai.rag.index")
    analyseur.add_argument("--taille", type=int, default=60, help="mots par passage")
    analyseur.add_argument("--chevauchement", type=int, default=15, help="mots partagés")
    analyseur.add_argument("--question", help="interroge l'index existant")
    analyseur.add_argument("-k", type=int, default=3, help="nombre de résultats")
    arguments = analyseur.parse_args(argv)
    reglages = get_settings()

    if arguments.question is not None:
        index = Index.charger(reglages.index_dir)
        for resultat in chercher(arguments.question, index, ollama_embed, arguments.k):
            print(f"{resultat['score']:.3f}  {resultat['source']:<32} {resultat['texte'][:70]}")
        return 0

    debut = time.perf_counter()
    index = construire_index(
        reglages.corpus_dir, ollama_embed, arguments.taille, arguments.chevauchement
    )
    index.enregistrer(reglages.index_dir)
    print(
        f"{len(index.morceaux)} morceaux de {arguments.taille} mots "
        f"(chevauchement {arguments.chevauchement}), "
        f"vecteurs de {index.vecteurs.shape[1]} nombres, "
        f"{time.perf_counter() - debut:.0f} s -> {reglages.index_dir}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
