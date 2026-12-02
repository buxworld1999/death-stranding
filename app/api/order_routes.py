"""Endpoints REST del Módulo 4: Pedidos, Entregas y Social Strand System (Endpoints 11-16)."""

from __future__ import annotations

from flask import Blueprint, Response, request

from app.services import order_service
from app.utils.responses import paginated_response, success_response
from app.utils.validators import (
    parse_bool_param,
    parse_enum_param,
    parse_pagination,
    require_json_object,
)

orders_api_bp = Blueprint("orders_api", __name__, url_prefix="/api/v1/orders")


@orders_api_bp.get("")
def list_orders() -> tuple[Response, int]:
    """Endpoint 11: GET /api/v1/orders."""
    page, limit = parse_pagination(request.args)
    order_type = parse_enum_param(request.args, "type", order_service.VALID_ORDER_TYPES)
    status = parse_enum_param(request.args, "status", order_service.VALID_ORDER_STATUSES)
    region = parse_enum_param(request.args, "region", order_service.VALID_REGIONS)
    fragility = parse_enum_param(
        request.args,
        "fragility",
        order_service.VALID_FRAGILITIES,
    )
    rank = parse_enum_param(request.args, "rank", order_service.VALID_RANKS)
    bt_zone = parse_bool_param(request.args, "bt_zone")
    origin_id = request.args.get("origin_facility_id")
    destination_id = request.args.get("destination_facility_id")
    sort_by = (
        parse_enum_param(
            request.args,
            "sort_by",
            order_service.VALID_SORT_FIELDS,
            default="created_at",
        )
        or "created_at"
    )
    sort_order = (
        parse_enum_param(
            request.args,
            "order",
            order_service.VALID_SORT_DIRECTIONS,
            default="desc",
        )
        or "desc"
    )

    items = order_service.list_orders(
        order_type=order_type,
        status=status,
        region=region,
        fragility=fragility,
        rank=rank,
        bt_zone=bt_zone,
        origin_facility_id=origin_id,
        destination_facility_id=destination_id,
        sort_by=sort_by,
        order=sort_order,
    )
    return paginated_response(items, page=page, limit=limit)


@orders_api_bp.get("/<string:order_id>")
def get_order(order_id: str) -> tuple[Response, int]:
    """Endpoint 12: GET /api/v1/orders/{id}."""
    return success_response(order_service.get_order_by_id(order_id))


@orders_api_bp.post("")
def create_order() -> tuple[Response, int]:
    """Endpoint 13: POST /api/v1/orders."""
    payload = require_json_object()
    created = order_service.create_order(payload)
    return success_response(created, status_code=201)


@orders_api_bp.patch("/<string:order_id>")
def update_order(order_id: str) -> tuple[Response, int]:
    """Endpoint 14: PATCH /api/v1/orders/{id}."""
    payload = require_json_object()
    updated = order_service.update_order(order_id, payload)
    return success_response(updated)


@orders_api_bp.post("/<string:order_id>/like")
def like_order(order_id: str) -> tuple[Response, int]:
    """Endpoint 15: POST /api/v1/orders/{id}/like."""
    payload = require_json_object(allow_empty=True)
    result = order_service.send_likes_to_order(order_id, payload)
    return success_response(result)


@orders_api_bp.delete("/<string:order_id>")
def delete_order(order_id: str) -> tuple[Response, int]:
    """Endpoint 16: DELETE /api/v1/orders/{id}."""
    result = order_service.delete_order(order_id)
    return success_response(result)
