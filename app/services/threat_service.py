"""Servicio de negocio para el registro táctico de BTs y facciones enemigas."""

from __future__ import annotations

from typing import Any

from app.extensions import store
from app.utils.exceptions import NotFoundError

VALID_THREAT_CATEGORIES = {"bt_gazer", "bt_catcher", "bt_boss", "mule", "homo_demens"}
VALID_DANGER_LEVELS = {"low", "medium", "high", "extreme"}
VALID_REGIONS = {"eastern", "central", "western"}


def list_threats(
    category: str | None = None,
    danger_level: str | None = None,
    region: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Lista amenazas filtrando por categoría, nivel de peligro, región y texto."""
    threats = store.list_collection("threats")
    if category:
        threats = [t for t in threats if t["category"] == category]
    if danger_level:
        threats = [t for t in threats if t["danger_level"] == danger_level]
    if region:
        threats = [t for t in threats if region in t["regions"]]
    if search:
        term = search.strip().lower()
        threats = [
            t
            for t in threats
            if term in t["name"].lower() or term in t["behavior"].lower()
        ]
    return threats


def get_threat_by_id(threat_id: str) -> dict[str, Any]:
    """Obtiene la ficha táctica de un BT o enemigo por ID o lanza 404."""
    threat = store.get_by_id("threats", threat_id)
    if threat is None:
        raise NotFoundError(
            f"No se encontró la amenaza con id '{threat_id}'.",
            code="THREAT_NOT_FOUND",
        )
    return threat
