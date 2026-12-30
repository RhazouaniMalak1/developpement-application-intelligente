"""Associe les clés de l'API aux rôles MaintAI."""

from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from maintai.config import get_settings


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> str:
    reglages = get_settings()
    if not reglages.api_key:
        raise HTTPException(500, "Clé technicien absente de la configuration")

    technicien = reglages.api_key.encode("utf-8")
    admin = (reglages.admin_key or "").encode("utf-8")
    if admin and compare_digest(admin, technicien):
        raise HTTPException(500, "Les deux rôles doivent avoir des clés distinctes")
    if x_api_key:
        presentee = x_api_key.encode("utf-8")
        if admin and compare_digest(presentee, admin):
            return "admin"
        if compare_digest(presentee, technicien):
            return "technicien"
    raise HTTPException(401, "Clé API absente ou invalide")


def require_admin(role: Annotated[str, Depends(require_api_key)]) -> str:
    if role != "admin":
        raise HTTPException(403, "Réservé à l'administrateur")
    return role
