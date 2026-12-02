"""Endpoints REST del Módulo 6: BTs (Entes Varados) y Enemigos (Endpoints 20-21)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import threat_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import parse_enum_param, parse_pagination

threats_api_bp = Blueprint("threats_api", __name__, url_prefix="/api/v1/threats")


@threats_api_bp.get("")
def list_threats() -> tuple[Response, int]:
    """Endpoint 20: GET /api/v1/threats."""
    page, limit = parse_pagination(request.args)
    category = parse_enum_param(
        request.args,
        "category",
        threat_service.VALID_THREAT_CATEGORIES,
    )
    danger_level = parse_enum_param(
        request.args,
        "danger_level",
        threat_service.VALID_DANGER_LEVELS,
    )
    region = parse_enum_param(request.args, "region", threat_service.VALID_REGIONS)
    search = request.args.get("search")

    items = threat_service.list_threats(
        category=category,
        danger_level=danger_level,
        region=region,
        search=search,
    )
    return paginated_response(items, page=page, limit=limit)


@threats_api_bp.get("/<string:threat_id>")
def get_threat(threat_id: str) -> tuple[Response, int]:
    """Endpoint 21: GET /api/v1/threats/{id}."""
    return success_response(threat_service.get_threat_by_id(threat_id))
