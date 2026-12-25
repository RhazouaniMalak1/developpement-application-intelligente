"""Authentification par clé API, transmise dans l'en-tête X-API-Key."""
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from delivai.config import get_settings


def _meme_cle(recue: str, attendue: str | None) -> bool:
    if not attendue or len(recue) != len(attendue):
        return False
    return secrets.compare_digest(recue, attendue)


def role_pour_journal(x_api_key: str | None) -> str:
    """Classe l'appel pour le journal, sans renvoyer la clé."""
    if not x_api_key:
        return "absent"
    settings = get_settings()
    if _meme_cle(x_api_key, settings.admin_key):
        return "admin"
    if _meme_cle(x_api_key, settings.api_key):
        return "operateur"
    return "refuse"


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Vérifie la clé et renvoie le rôle : operateur ou admin."""
    settings = get_settings()
    if not settings.api_key and not settings.admin_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Clé API non configurée sur le serveur",
        )
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé absente. Demandez-la à un responsable.",
        )
    if _meme_cle(x_api_key, settings.admin_key):
        return "admin"
    if _meme_cle(x_api_key, settings.api_key):
        return "operateur"
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Clé incorrecte. Demandez-la à un responsable.",
    )


Role = Annotated[str, Depends(require_api_key)]


def require_admin(role: Role) -> str:
    """Refuse l'appel si la clé n'est pas celle de l'administrateur."""
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cette action est réservée au responsable.",
        )
    return role
