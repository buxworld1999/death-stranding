"""Endpoints REST del Módulo 1: Ficha técnica del juego y Episodios (Endpoints 1-3)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import game_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

game_api_bp = Blueprint("game_api", __name__, url_prefix="/api/v1")


@game_api_bp.get("/game")
def get_game() -> tuple[Response, int]:
    """Endpoint 1: GET /api/v1/game."""
    return success_response(game_service.get_game_info())


@game_api_bp.get("/episodes")
def list_episodes() -> tuple[Response, int]:
    """Endpoint 2: GET /api/v1/episodes."""
    page, limit = parse_pagination(request.args)
    region_focus = parse_enum_param(
        request.args,
        "region_focus",
        game_service.VALID_EPISODE_REGIONS,
    )
    has_boss = parse_bool_param(request.args, "has_boss")
    search = request.args.get("search")

    items = game_service.list_episodes(
        region_focus=region_focus,
        has_boss=has_boss,
        search=search,
    )
    return paginated_response(items, page=page, limit=limit)


@game_api_bp.get("/episodes/<string:episode_id>")
def get_episode(episode_id: str) -> tuple[Response, int]:
    """Endpoint 3: GET /api/v1/episodes/{id}."""
    return success_response(game_service.get_episode_by_id(episode_id))
