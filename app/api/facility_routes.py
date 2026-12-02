"""Endpoints REST del Módulo 3: Instalaciones de la Red Quiral (Endpoints 7-10)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import facility_service, order_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import (
    parse_bool_param,
    parse_enum_param,
    parse_pagination,
    require_json_object,
)

facilities_api_bp = Blueprint("facilities_api", __name__, url_prefix="/api/v1/facilities")


@facilities_api_bp.get("")
def list_facilities() -> tuple[Response, int]:
    """Endpoint 7: GET /api/v1/facilities."""
    page, limit = parse_pagination(request.args)
    region = parse_enum_param(request.args, "region", facility_service.VALID_REGIONS)
    facility_type = parse_enum_param(
        request.args,
        "type",
        facility_service.VALID_FACILITY_TYPES,
    )
    connected = parse_bool_param(request.args, "connected")
    search = request.args.get("search")

    items = facility_service.list_facilities(
        region=region,
        facility_type=facility_type,
        connected=connected,
        search=search,
    )
    return paginated_response(items, page=page, limit=limit)


@facilities_api_bp.get("/<string:facility_id>")
def get_facility(facility_id: str) -> tuple[Response, int]:
    """Endpoint 8: GET /api/v1/facilities/{id}."""
    return success_response(facility_service.get_facility_by_id(facility_id))


@facilities_api_bp.get("/<string:facility_id>/orders")
def list_facility_orders(facility_id: str) -> tuple[Response, int]:
    """Endpoint 9: GET /api/v1/facilities/{id}/orders."""
    page, limit = parse_pagination(request.args)
    direction = (
        parse_enum_param(
            request.args,
            "direction",
            facility_service.VALID_DIRECTIONS,
            default="all",
        )
        or "all"
    )
    status = parse_enum_param(
        request.args,
        "status",
        order_service.VALID_ORDER_STATUSES,
    )
    items = facility_service.list_orders_for_facility(
        facility_id=facility_id,
        direction=direction,
        status=status,
    )
    return paginated_response(items, page=page, limit=limit)


@facilities_api_bp.patch("/<string:facility_id>/connection")
def update_facility_connection(facility_id: str) -> tuple[Response, int]:
    """Endpoint 10: PATCH /api/v1/facilities/{id}/connection."""
    payload = require_json_object()
    updated = facility_service.update_facility_connection(facility_id, payload)
    return success_response(updated)
