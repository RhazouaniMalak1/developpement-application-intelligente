"""Journal local des estimations et des accès, sans clé ni corps de requête."""
import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

_verrou = Lock()


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ajouter(chemin: Path, ligne: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    texte = json.dumps(ligne, ensure_ascii=False)
    with _verrou:
        with chemin.open("a", encoding="utf-8") as fichier:
            fichier.write(texte + "\n")


def _lire(chemin: Path) -> list[dict]:
    if not chemin.exists():
        return []
    lignes = []
    for brut in chemin.read_text(encoding="utf-8").splitlines():
        if brut.strip():
            lignes.append(json.loads(brut))
    return lignes


def enregistrer_prediction(
    dossier: Path,
    role: str,
    commande: dict,
    resultat: dict,
) -> dict:
    """Enregistre une estimation. La clé d'accès n'est pas écrite."""
    ligne = {
        "id": uuid4().hex,
        "date": _maintenant(),
        "role": role,
        "nature": "estimation",
        "commande": commande,
        "late_probability": resultat["late_probability"],
        "is_late": resultat["is_late"],
        "threshold": resultat["threshold"],
    }
    _ajouter(dossier / "predictions.jsonl", ligne)
    return ligne


def lire_statuts_reels(dossier: Path) -> dict[str, int]:
    """Dernier statut réel enregistré pour chaque estimation."""
    statuts: dict[str, int] = {}
    for ligne in _lire(dossier / "statuts_reels.jsonl"):
        identifiant = str(ligne.get("id", ""))
        if identifiant and ligne.get("retard") in (0, 1):
            statuts[identifiant] = int(ligne["retard"])
    return statuts


def enregistrer_statut_reel(dossier: Path, prediction_id: str, retard: int, role: str) -> dict:
    """Enregistre le retard réellement constaté après la livraison."""
    ligne = {
        "id": prediction_id,
        "date": _maintenant(),
        "role": role,
        "retard": int(retard),
    }
    _ajouter(dossier / "statuts_reels.jsonl", ligne)
    return ligne


def lire_predictions(dossier: Path, alerte: bool | None = None) -> list[dict]:
    """Relit les estimations. `alerte` filtre les lignes signalées ou non."""
    lignes = _lire(dossier / "predictions.jsonl")
    statuts = lire_statuts_reels(dossier)
    for ligne in lignes:
        ligne["statut_reel"] = statuts.get(str(ligne.get("id")))
    if alerte is None:
        return lignes
    return [ligne for ligne in lignes if bool(ligne.get("is_late")) is alerte]


def enregistrer_acces(
    dossier: Path,
    methode: str,
    route: str,
    role: str,
    statut: int,
) -> None:
    """Trace un appel : méthode, route, rôle et code. Aucune clé, aucun corps."""
    _ajouter(
        dossier / "acces.jsonl",
        {
            "date": _maintenant(),
            "methode": methode,
            "route": route,
            "role": role,
            "statut": statut,
        },
    )
