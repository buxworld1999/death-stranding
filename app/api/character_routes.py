"""Endpoints REST del Módulo 2: Personajes y pedidos asociados (Endpoints 4-6)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import character_service, order_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

characters_api_bp = Blueprint("characters_api", __name__, url_prefix="/api/v1/characters")


@characters_api_bp.get("")
def list_characters() -> tuple[Response, int]:
    """Endpoint 4: GET /api/v1/characters."""
    page, limit = parse_pagination(request.args)
    faction = parse_enum_param(
        request.args,
        "faction",
        character_service.VALID_FACTIONS,
    )
    has_dooms = parse_bool_param(request.args, "has_dooms")
    is_repatriate = parse_bool_param(request.args, "is_repatriate")
    search = request.args.get("search")

    items = character_service.list_characters(
        faction=faction,
        has_dooms=has_dooms,
        is_repatriate=is_repatriate,
        search=search,
    )
    return paginated_response(items, page=page, limit=limit)


@characters_api_bp.get("/<string:character_id>")
def get_character(character_id: str) -> tuple[Response, int]:
    """Endpoint 5: GET /api/v1/characters/{id}."""
    return success_response(character_service.get_character_by_id(character_id))


@characters_api_bp.get("/<string:character_id>/orders")
def list_character_orders(character_id: str) -> tuple[Response, int]:
    """Endpoint 6: GET /api/v1/characters/{id}/orders."""
    page, limit = parse_pagination(request.args)
    role = (
        parse_enum_param(
            request.args,
            "role",
            character_service.VALID_CHARACTER_ROLES,
            default="all",
        )
        or "all"
    )
    status = parse_enum_param(
        request.args,
        "status",
        order_service.VALID_ORDER_STATUSES,
    )
    items = character_service.list_orders_for_character(
        character_id=character_id,
        role=role,
        status=status,
    )
    return paginated_response(items, page=page, limit=limit)
