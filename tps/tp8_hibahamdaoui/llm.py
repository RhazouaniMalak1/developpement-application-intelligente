"""Transforme un signalement de maintenance en incident structuré."""

import sys
from collections.abc import Callable
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from maintai.config import get_settings

LLM = Callable[[str], str]


class Incident(BaseModel):
    """Champs attendus pour un signalement de technicien."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def ollama(consigne: str, schema: dict | None = None) -> str:
    """Récupère la réponse complète du modèle local."""
    reglages = get_settings()
    requete = {
        "model": reglages.llm_model,
        "messages": [{"role": "user", "content": consigne}],
        "stream": False,
        "options": {"temperature": 0},
    }
    if schema is not None:
        requete["format"] = schema
    reponse = httpx.post(f"{reglages.llm_url}/api/chat", json=requete, timeout=120)
    reponse.raise_for_status()
    return reponse.json()["message"]["content"]


def ollama_incident(consigne: str) -> str:
    return ollama(consigne, schema=Incident.model_json_schema())


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Valide la réponse et transmet l'erreur au modèle pour un seul nouvel essai."""
    consigne = (
        "Analyse le signalement ci-dessous et produis uniquement un objet JSON "
        "avec machine, symptome, urgence (de 1 à 3) et temperature_c. "
        "Utilise null si la température est absente.\n\n"
        f"Signalement : {message}"
    )
    try:
        return Incident.model_validate_json(llm(consigne))
    except ValidationError as erreur:
        correction = f"{consigne}\n\nErreur de validation : {erreur}\nCorrige le JSON."

    try:
        return Incident.model_validate_json(llm(correction))
    except ValidationError as erreur:
        raise ValueError("Le LLM n'a pas produit de JSON valide") from erreur


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        print('Usage : python -m maintai.llm "message du technicien"')
        return 2

    incident = extraire_incident(" ".join(arguments), ollama_incident)
    print(incident.model_dump_json())
    return 0


if __name__ == "__main__":
    sys.exit(main())
