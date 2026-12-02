"""Servicio de negocio para la ficha técnica del juego y sus episodios."""

from __future__ import annotations

from typing import Any

from app.extensions import store
from app.utils.exceptions import NotFoundError

VALID_EPISODE_REGIONS = {"eastern", "central", "western", "multiple"}


def get_game_info() -> dict[str, Any]:
    """Retorna la ficha técnica completa de Death Stranding y Director's Cut."""
    return store.get_game()


def list_episodes(
    region_focus: str | None = None,
    has_boss: bool | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Lista episodios aplicando filtros opcionales de región, jefe y texto."""
    episodes = store.list_collection("episodes")
    if region_focus:
        episodes = [ep for ep in episodes if ep["region_focus"] == region_focus]
    if has_boss is not None:
        episodes = [ep for ep in episodes if ep["has_boss"] is has_boss]
    if search:
        term = search.strip().lower()
        episodes = [
            ep
            for ep in episodes
            if term in ep["title"].lower() or term in ep["summary"].lower()
        ]
    episodes.sort(key=lambda ep: ep["number"])
    return episodes


def get_episode_by_id(episode_id: str) -> dict[str, Any]:
    """Obtiene el detalle de un episodio o lanza error 404 si no existe."""
    episode = store.get_by_id("episodes", episode_id)
    if episode is None:
        raise NotFoundError(
            f"No se encontró el episodio con id '{episode_id}'.",
            code="EPISODE_NOT_FOUND",
        )
    return episode
