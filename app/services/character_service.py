"""Servicio de negocio para el directorio de personajes y sus pedidos asociados."""

from __future__ import annotations

from typing import Any

from app.extensions import store
from app.utils.exceptions import NotFoundError

VALID_FACTIONS = {"Bridges", "UCA", "Fragile Express", "Homo Demens", "Independent"}
VALID_CHARACTER_ROLES = {"requester", "porter", "all"}


def list_characters(
    faction: str | None = None,
    has_dooms: bool | None = None,
    is_repatriate: bool | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Filtra personajes por facción, DOOMS, repatriación y búsqueda textual."""
    characters = store.list_collection("characters")
    if faction:
        characters = [ch for ch in characters if ch["faction"] == faction]
    if has_dooms is not None:
        characters = [ch for ch in characters if ch["has_dooms"] is has_dooms]
    if is_repatriate is not None:
        characters = [ch for ch in characters if ch["is_repatriate"] is is_repatriate]
    if search:
        term = search.strip().lower()
        characters = [
            ch
            for ch in characters
            if term in ch["name"].lower()
            or term in ch["alias"].lower()
            or term in ch["actor"].lower()
        ]
    return characters


def get_character_by_id(character_id: str) -> dict[str, Any]:
    """Obtiene un personaje por ID o lanza 404."""
    character = store.get_by_id("characters", character_id)
    if character is None:
        raise NotFoundError(
            f"No se encontró el personaje con id '{character_id}'.",
            code="CHARACTER_NOT_FOUND",
        )
    return character


def list_orders_for_character(
    character_id: str,
    role: str = "all",
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Lista los pedidos vinculados a un personaje como solicitante o portador."""
    get_character_by_id(character_id)
    orders = store.list_collection("orders")

    if role == "requester":
        filtered = [o for o in orders if o["requester_character_id"] == character_id]
    elif role == "porter":
        filtered = [o for o in orders if o["porter_character_id"] == character_id]
    else:
        filtered = [
            o
            for o in orders
            if o["requester_character_id"] == character_id
            or o["porter_character_id"] == character_id
        ]

    if status:
        filtered = [o for o in filtered if o["status"] == status]

    return filtered
