"""Vistas Web Jinja2 para el directorio y perfiles de personajes."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from app.services import character_service, facility_service, game_service
from app.utils.responses import paginate_items
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

characters_web_bp = Blueprint("characters_web", __name__, url_prefix="/characters")


@characters_web_bp.get("")
def list_view() -> str:
    """Directorio filtrable y paginado de personajes."""
    page, limit = parse_pagination(request.args)
    faction = parse_enum_param(request.args, "faction", character_service.VALID_FACTIONS)
    has_dooms = parse_bool_param(request.args, "has_dooms")
    is_repatriate = parse_bool_param(request.args, "is_repatriate")
    search = request.args.get("search", "").strip()

    all_items = character_service.list_characters(
        faction=faction,
        has_dooms=has_dooms,
        is_repatriate=is_repatriate,
        search=search or None,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}

    return render_template(
        "characters/list.html",
        characters=items,
        meta=meta,
        facilities_map=facilities_map,
        factions=sorted(character_service.VALID_FACTIONS),
        filters={
            "faction": faction or "",
            "has_dooms": "" if has_dooms is None else str(has_dooms).lower(),
            "is_repatriate": "" if is_repatriate is None else str(is_repatriate).lower(),
            "search": search,
        },
    )


@characters_web_bp.get("/<string:character_id>")
def detail_view(character_id: str) -> str:
    """Ficha detallada de un personaje con su instalación base y pedidos."""
    character = character_service.get_character_by_id(character_id)
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}
    base_facility = (
        facilities_map.get(character["base_facility_id"])
        if character["base_facility_id"]
        else None
    )
    first_episode = game_service.get_episode_by_id(character["first_episode_id"])
    related_orders = character_service.list_orders_for_character(character_id)

    return render_template(
        "characters/detail.html",
        character=character,
        base_facility=base_facility,
        first_episode=first_episode,
        related_orders=related_orders,
        facilities_map=facilities_map,
    )
