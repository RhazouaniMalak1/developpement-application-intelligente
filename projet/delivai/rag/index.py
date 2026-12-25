import argparse
import json
import os
import re
from collections.abc import Callable
from pathlib import Path

import httpx
import numpy as np

from delivai.config import ROOT
from delivai.libelles import nom_document

CORPUS_DIR = ROOT / "corpus"
INDEX_DIR = ROOT / "index"

ACCES_RE = re.compile(r"^<!--\s*acces:\s*(\w+)\s*-->")
SUSPECT_RE = re.compile(
    r"\b(ignore|oublie|ignorez|oubliez)\b.{0,40}\b(consignes?|instructions?|r[eè]gles?)\b"
    r"|\b(system prompt|tu es maintenant|you are now)\b",
    re.IGNORECASE,
)
MOT_RE = re.compile(r"[a-zàâäéèêëïîôùûüç0-9]{3,}", re.IGNORECASE)


def niveau_acces(texte: str) -> str:
    """Lit le niveau d'accès au tout début du document, sinon 'tous'."""
    match = ACCES_RE.match(texte.lstrip())
    return match.group(1) if match else "tous"


def lister_documents(corpus_dir: Path, role: str) -> list[dict]:
    """Liste les documents autorisés pour le rôle, sans la phrase d'injection."""
    documents = []
    for fichier in sorted(corpus_dir.glob("*.md")):
        brut = fichier.read_text(encoding="utf-8")
        acces = niveau_acces(brut)
        if role != "admin" and acces != "tous":
            continue
        propre, _retirees = retirer_injections(brut)
        lignes = [
            ligne
            for ligne in propre.splitlines()
            if not ACCES_RE.match(ligne.strip())
        ]
        texte = "\n".join(lignes).strip()
        titre = fichier.stem
        for ligne in texte.splitlines():
            if ligne.startswith("# "):
                titre = ligne[2:].strip()
                break
        documents.append(
            {
                "fichier": fichier.name,
                "titre": titre,
                "acces": acces,
                "contenu": texte,
            }
        )
    return documents


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Écarte les phrases contenant une tentative d'injection, sans casser les titres."""
    retirees: list[str] = []
    lignes_propres: list[str] = []
    for ligne in texte.splitlines():
        if not ligne.strip():
            lignes_propres.append("")
            continue
        phrases = re.split(r"(?<=[.!?])\s+", ligne.strip())
        gardees: list[str] = []
        for phrase in phrases:
            if SUSPECT_RE.search(phrase):
                retirees.append(phrase)
            elif phrase:
                gardees.append(phrase)
        if gardees:
            lignes_propres.append(" ".join(gardees))
    return "\n".join(lignes_propres).strip(), retirees


def decouper(texte: str, taille: int = 1200, recouvrement: int = 80) -> list[str]:
    """Découpe un texte trop long, en évitant de couper au milieu d'un mot."""
    texte = texte.strip()
    if not texte:
        return []
    if len(texte) <= taille:
        return [texte]
    morceaux: list[str] = []
    debut = 0
    while debut < len(texte):
        fin = min(len(texte), debut + taille)
        if fin < len(texte):
            coupe = texte.rfind("\n", debut, fin)
            if coupe <= debut:
                coupe = texte.rfind(" ", debut, fin)
            if coupe > debut:
                fin = coupe
        bout = texte[debut:fin].strip()
        if bout:
            morceaux.append(bout)
        if fin >= len(texte):
            break
        debut = max(fin - recouvrement, debut + 1)
    return morceaux


def titre_document(texte: str, source: str) -> str:
    for ligne in texte.splitlines():
        if ligne.startswith("# "):
            return ligne[2:].strip()
    return nom_document(source)


def decouper_document(texte: str, source: str, acces: str) -> list[dict]:
    """Découpe un document par sections Markdown, avec métadonnées."""
    titre = titre_document(texte, source)
    sections: list[tuple[str, str]] = []
    courant = "Introduction"
    blocs: list[str] = []
    for ligne in texte.splitlines():
        if ligne.startswith("## "):
            if blocs:
                sections.append((courant, "\n".join(blocs).strip()))
            courant = ligne[3:].strip()
            blocs = [ligne]
        else:
            blocs.append(ligne)
    if blocs:
        sections.append((courant, "\n".join(blocs).strip()))

    morceaux: list[dict] = []
    for section, contenu in sections:
        if not contenu:
            continue
        for texte_morceau in decouper(contenu):
            morceaux.append(
                {
                    "source": source,
                    "titre": titre,
                    "section": section,
                    "acces": acces,
                    "texte": texte_morceau,
                }
            )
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


def _mots(texte: str) -> set[str]:
    return {mot.lower() for mot in MOT_RE.findall(texte)}


def score_lexical(question: str, texte: str) -> float:
    """Part des mots utiles de la question présents dans le passage."""
    mots_question = _mots(question)
    if not mots_question:
        return 0.0
    return len(mots_question & _mots(texte)) / len(mots_question)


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
        chunks.extend(decouper_document(propre, fichier.name, acces))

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
    """Retourne les k morceaux les plus proches autorisés pour ce rôle.

    Le score combine la proximité vectorielle et un recouvrement de mots.
    Le filtre de rôle est appliqué avant le classement.
    """
    chunks, embeddings = index
    q_vec = _normaliser(embed_fn([question]))[0]
    scores_vecteur = embeddings @ q_vec
    scores_lexicaux = np.array(
        [score_lexical(question, c["texte"]) for c in chunks],
        dtype=np.float32,
    )
    scores = 0.7 * scores_vecteur + 0.3 * scores_lexicaux

    if role != "admin":
        acces_ok = np.array([c.get("acces", "tous") == "tous" for c in chunks])
        scores = np.where(acces_ok, scores, -np.inf)
        scores_vecteur = np.where(acces_ok, scores_vecteur, -np.inf)

    valides = np.where(np.isfinite(scores))[0]
    if len(valides) == 0:
        return []

    top_idx = valides[np.argsort(scores[valides])[::-1][:k]]
    resultats = []
    for i in top_idx:
        resultats.append(
            {
                **chunks[i],
                "score": float(scores[i]),
                "score_vecteur": float(scores_vecteur[i]),
                "score_lexical": float(scores_lexicaux[i]),
            }
        )
    return resultats


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit l'index RAG DelivAI")
    parser.add_argument("--corpus", type=Path, default=CORPUS_DIR)
    parser.add_argument("--index", type=Path, default=INDEX_DIR)
    args = parser.parse_args()
    nb, _ = construire_index(corpus_dir=args.corpus, index_dir=args.index)
    print(f"Index construit : {nb} morceaux dans {args.index}")


if __name__ == "__main__":
    main()
