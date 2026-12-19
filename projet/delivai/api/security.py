import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from delivai.config import get_settings


def require_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
) -> str:
    """Vérifie la clé API dans X-API-Key et renvoie le rôle ('admin' ou 'operateur')."""
    settings = get_settings()
    if not settings.api_key and not settings.admin_key:
        raise HTTPException(
            status_code=500,
            detail="Clé API non configurée sur le serveur (.env manquant).",
        )

    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Clé API absente ou invalide")

    if settings.admin_key and secrets.compare_digest(x_api_key, settings.admin_key):
        return "admin"

    if settings.api_key and secrets.compare_digest(x_api_key, settings.api_key):
        return "operateur"

    raise HTTPException(status_code=401, detail="Clé API absente ou invalide")


Role = Annotated[str, Depends(require_api_key)]


def require_admin(role: Role) -> str:
    """Vérifie que l'appelant possède le rôle administrateur."""
    if role != "admin":
        raise HTTPException(status_code=403, detail="Accès réservé à l'administrateur")
    return role