import argparse
import json
import os
import re
from collections.abc import Callable
from pathlib import Path

import httpx
import numpy as np

from delivai.config import ROOT

CORPUS_DIR = ROOT / "corpus"
INDEX_DIR = ROOT / "index"

ACCES_RE = re.compile(r"^<!--\s*acces:\s*(\w+)\s*-->")
SUSPECT_RE = re.compile(
    r"\b(ignore|oublie)\b.{0,40}\b(consignes?|instructions?|r[eè]gles?)\b",
    re.IGNORECASE,
)


def niveau_acces(texte: str) -> str:
    """Lit le niveau d'accès au tout début du document, sinon 'tous'."""
    match = ACCES_RE.match(texte.lstrip())
    return match.group(1) if match else "tous"


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Écarte les phrases contenant une tentative d'injection de consigne."""
    phrases = re.split(r"(?<=[.!?])\s+", texte.strip())
    propres: list[str] = []
    retirees: list[str] = []
    for phrase in phrases:
        if SUSPECT_RE.search(phrase):
            retirees.append(phrase)
        elif phrase:
            propres.append(phrase)
    return " ".join(propres), retirees


def decouper(texte: str, taille: int = 400, recouvrement: int = 50) -> list[str]:
    """Découpe un texte propre en morceaux avec recouvrement."""
    texte = texte.strip()
    if not texte:
        return []
    if len(texte) <= taille:
        return [texte]
    morceaux: list[str] = []
    pas = max(1, taille - recouvrement)
    for debut in range(0, len(texte), pas):
        bout = texte[debut : debut + taille].strip()
        if bout:
            morceaux.append(bout)
        if debut + taille >= len(texte):
            break
    return morceaux


def embed_ollama(
    textes: list[str],
    url: str | None = None,
    model: str = "qwen3-embedding:0.6b",
) -> np.ndarray:
    """Calcule les embeddings via le serveur Ollama."""
    base_url = url or os.getenv("DELIVAI_LLM_URL", "http://127.0.0.1:11434")
    resp = httpx.post(
        f"{base_url.rstrip('/')}/api/embed",
        json={"model": model, "input": textes},
        timeout=60.0,
    )
    resp.raise_for_status()
    return np.array(resp.json()["embeddings"], dtype=np.float32)


def _normaliser(vecs: np.ndarray) -> np.ndarray:
    normes = np.linalg.norm(vecs, axis=1, keepdims=True)
    normes = np.where(normes == 0, 1.0, normes)
    return vecs / normes


def construire_index(
    corpus_dir: Path = CORPUS_DIR,
    index_dir: Path = INDEX_DIR,
    embed_fn: Callable[[list[str]], np.ndarray] = embed_ollama,
) -> tuple[int, list[str]]:
    """Indexe tous les fichiers .md de corpus_dir et sauvegarde dans index_dir."""
    chunks: list[dict] = []
    toutes_retirees: list[str] = []

    for fichier in sorted(corpus_dir.glob("*.md")):
        brut = fichier.read_text(encoding="utf-8")
        acces = niveau_acces(brut)
        propre, retirees = retirer_injections(brut)
        for p in retirees:
            print(f"Phrase retirée de {fichier.name} : {p}")
            toutes_retirees.append(f"{fichier.name}: {p}")
        for morceau in decouper(propre):
            chunks.append({"source": fichier.name, "acces": acces, "texte": morceau})

    if not chunks:
        raise ValueError(f"Aucun morceau trouvé dans {corpus_dir}")

    embeddings = _normaliser(embed_fn([c["texte"] for c in chunks]))
    index_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / "chunks.json").write_text(
        json.dumps(chunks, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    np.save(index_dir / "embeddings.npy", embeddings)
    return len(chunks), toutes_retirees


def charger_index(index_dir: Path = INDEX_DIR) -> tuple[list[dict], np.ndarray] | None:
    """Charge l'index depuis index_dir, ou None s'il n'existe pas encore."""
    chunks_path = index_dir / "chunks.json"
    emb_path = index_dir / "embeddings.npy"
    if not chunks_path.exists() or not emb_path.exists():
        return None
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    embeddings = np.load(emb_path)
    return chunks, embeddings


def chercher(
    question: str,
    index: tuple[list[dict], np.ndarray],
    embed_fn: Callable[[list[str]], np.ndarray] = embed_ollama,
    k: int = 3,
    role: str = "operateur",
) -> list[dict]:
    """Retourne les k morceaux les plus proches autorisés pour ce rôle."""
    chunks, embeddings = index
    q_vec = _normaliser(embed_fn([question]))[0]
    scores = embeddings @ q_vec

    if role != "admin":
        acces_ok = np.array([c.get("acces", "tous") == "tous" for c in chunks])
        scores = np.where(acces_ok, scores, -np.inf)

    valides = np.where(np.isfinite(scores))[0]
    if len(valides) == 0:
        return []

    top_idx = valides[np.argsort(scores[valides])[::-1][:k]]
    return [{**chunks[i], "score": float(scores[i])} for i in top_idx]


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit l'index RAG DelivAI")
    parser.add_argument("--corpus", type=Path, default=CORPUS_DIR)
    parser.add_argument("--index", type=Path, default=INDEX_DIR)
    args = parser.parse_args()
    nb, _ = construire_index(corpus_dir=args.corpus, index_dir=args.index)
    print(f"Index construit : {nb} morceaux dans {args.index}")


if __name__ == "__main__":
    main()