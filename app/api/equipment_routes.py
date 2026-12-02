"""Endpoints REST del Módulo 5: Equipamiento y Vehículos (Endpoints 17-19)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import equipment_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import (
    parse_bool_param,
    parse_enum_param,
    parse_int_param,
    parse_pagination,
    require_json_object,
)

equipment_api_bp = Blueprint("equipment_api", __name__, url_prefix="/api/v1/equipment")


@equipment_api_bp.get("")
def list_equipment() -> tuple[Response, int]:
    """Endpoint 17: GET /api/v1/equipment."""
    page, limit = parse_pagination(request.args)
    category = parse_enum_param(
        request.args,
        "category",
        equipment_service.VALID_EQUIPMENT_CATEGORIES,
    )
    level = parse_int_param(request.args, "level", allowed=equipment_service.VALID_LEVELS)
    is_directors_cut = parse_bool_param(request.args, "is_directors_cut")
    unlock_facility_id = request.args.get("unlock_facility_id")
    search = request.args.get("search")

    items = equipment_service.list_equipment(
        category=category,
        level=level,
        is_directors_cut=is_directors_cut,
        unlock_facility_id=unlock_facility_id,
        search=search,
    )
    return paginated_response(items, page=page, limit=limit)


@equipment_api_bp.get("/<string:equipment_id>")
def get_equipment(equipment_id: str) -> tuple[Response, int]:
    """Endpoint 18: GET /api/v1/equipment/{id}."""
    return success_response(equipment_service.get_equipment_by_id(equipment_id))


@equipment_api_bp.post("")
def create_equipment() -> tuple[Response, int]:
    """Endpoint 19: POST /api/v1/equipment."""
    payload = require_json_object()
    created = equipment_service.create_equipment(payload)
    return success_response(created, status_code=201)
