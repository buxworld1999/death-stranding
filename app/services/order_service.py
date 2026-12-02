"""Servicio de negocio para pedidos de entrega, cálculo de rango y Likes."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from app.extensions import store
from app.utils.exceptions import (
    BadRequestError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)

VALID_ORDER_TYPES = {"story", "standard", "urgent", "recovery"}
VALID_ORDER_STATUSES = {"pending", "in_transit", "delivered", "failed"}
VALID_REGIONS = {"eastern", "central", "western"}
VALID_FRAGILITIES = {"low", "medium", "high", "extreme"}
VALID_TIMEFALL_RISKS = {"low", "medium", "high"}
VALID_RANKS = {"LoL", "S", "A", "B", "C"}
VALID_SORT_FIELDS = {"created_at", "cargo_weight_kg", "likes"}
VALID_SORT_DIRECTIONS = {"asc", "desc"}


def _is_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def _is_int(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def calculate_delivery_rank(
    damage_percent: float,
    order_type: str,
    bt_zone: bool,
) -> str:
    """Calcula automáticamente el rango de entrega según la Regla 5.2."""
    if damage_percent == 0 and (order_type == "urgent" or bt_zone is True):
        return "LoL"
    if damage_percent <= 5:
        return "S"
    if damage_percent <= 20:
        return "A"
    if damage_percent <= 50:
        return "B"
    return "C"


def _next_order_identifiers(existing_orders: list[dict[str, Any]]) -> tuple[str, str]:
    max_num = 0
    for item in existing_orders:
        for candidate in (item.get("id", ""), item.get("order_code", "")):
            match = re.search(r"(\d+)$", str(candidate))
            if match:
                max_num = max(max_num, int(match.group(1)))
    next_num = max_num + 1
    return f"ord-{next_num:03d}", f"ORD-{next_num:03d}"


def list_orders(
    order_type: str | None = None,
    status: str | None = None,
    region: str | None = None,
    fragility: str | None = None,
    rank: str | None = None,
    bt_zone: bool | None = None,
    origin_facility_id: str | None = None,
    destination_facility_id: str | None = None,
    sort_by: str = "created_at",
    order: str = "desc",
) -> list[dict[str, Any]]:
    """Lista pedidos aplicando filtros combinables y ordenamiento."""
    orders = store.list_collection("orders")
    if order_type:
        orders = [o for o in orders if o["type"] == order_type]
    if status:
        orders = [o for o in orders if o["status"] == status]
    if region:
        orders = [o for o in orders if o["region"] == region]
    if fragility:
        orders = [o for o in orders if o["fragility"] == fragility]
    if rank:
        orders = [o for o in orders if o["rank"] == rank]
    if bt_zone is not None:
        orders = [o for o in orders if o["route_hazards"]["bt_zone"] is bt_zone]
    if origin_facility_id:
        orders = [o for o in orders if o["origin_facility_id"] == origin_facility_id]
    if destination_facility_id:
        orders = [o for o in orders if o["destination_facility_id"] == destination_facility_id]

    reverse = order == "desc"
    orders.sort(key=lambda item: item[sort_by], reverse=reverse)
    return orders


def get_order_by_id(order_id: str) -> dict[str, Any]:
    """Obtiene un pedido por su identificador o lanza error 404."""
    found = store.get_by_id("orders", order_id)
    if found is None:
        raise NotFoundError(
            f"No se encontró el pedido con id '{order_id}'.",
            code="ORDER_NOT_FOUND",
        )
    return found


def create_order(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida y registra un nuevo pedido en la terminal Bridges (Regla 5.1)."""
    required_fields = [
        "title",
        "description",
        "type",
        "cargo_weight_kg",
        "cargo_units",
        "fragility",
        "origin_facility_id",
        "destination_facility_id",
        "region",
        "route_hazards",
    ]
    missing = [f for f in required_fields if f not in payload]
    if missing:
        raise BadRequestError(
            f"Faltan campos obligatorios: {', '.join(missing)}.",
            details=[{"field": f, "issue": "Campo obligatorio ausente."} for f in missing],
        )

    title = str(payload["title"]).strip() if isinstance(payload["title"], str) else ""
    description = (
        str(payload["description"]).strip() if isinstance(payload["description"], str) else ""
    )
    if not title or not description:
        raise BadRequestError(
            "Los campos 'title' y 'description' deben ser textos no vacíos.",
            details=[{"field": "title", "issue": "Se requiere texto no vacío."}],
        )

    order_type = payload["type"]
    if order_type not in VALID_ORDER_TYPES:
        raise BusinessRuleError(
            f"Tipo de pedido inválido: '{order_type}'.",
            code="INVALID_ORDER_TYPE",
            details=[
                {
                    "field": "type",
                    "issue": f"Permitidos: {', '.join(sorted(VALID_ORDER_TYPES))}.",
                }
            ],
        )

    fragility = payload["fragility"]
    if fragility not in VALID_FRAGILITIES:
        raise BusinessRuleError(
            f"Nivel de fragilidad inválido: '{fragility}'.",
            code="INVALID_FRAGILITY",
            details=[
                {
                    "field": "fragility",
                    "issue": f"Permitidos: {', '.join(sorted(VALID_FRAGILITIES))}.",
                }
            ],
        )

    region = payload["region"]
    if region not in VALID_REGIONS:
        raise BusinessRuleError(
            f"Región inválida: '{region}'.",
            code="INVALID_REGION",
            details=[
                {
                    "field": "region",
                    "issue": f"Permitidos: {', '.join(sorted(VALID_REGIONS))}.",
                }
            ],
        )

    weight = payload["cargo_weight_kg"]
    units = payload["cargo_units"]
    if not _is_number(weight) or float(weight) <= 0:
        raise BusinessRuleError(
            "El peso de carga 'cargo_weight_kg' debe ser mayor que 0.",
            code="INVALID_CARGO_SPECS",
            details=[{"field": "cargo_weight_kg", "issue": "Debe ser un número > 0."}],
        )
    if not _is_int(units) or units < 1:
        raise BusinessRuleError(
            "La cantidad de cajas 'cargo_units' debe ser un entero >= 1.",
            code="INVALID_CARGO_SPECS",
            details=[{"field": "cargo_units", "issue": "Debe ser un entero >= 1."}],
        )

    origin_id = payload["origin_facility_id"]
    destination_id = payload["destination_facility_id"]
    if not isinstance(origin_id, str) or store.get_by_id("facilities", origin_id) is None:
        raise NotFoundError(
            f"La instalación de origen '{origin_id}' no existe.",
            code="FACILITY_NOT_FOUND",
        )
    if (
        not isinstance(destination_id, str)
        or store.get_by_id("facilities", destination_id) is None
    ):
        raise NotFoundError(
            f"La instalación de destino '{destination_id}' no existe.",
            code="FACILITY_NOT_FOUND",
        )
    if origin_id == destination_id:
        raise BusinessRuleError(
            "La instalación de origen y la de destino no pueden ser la misma.",
            code="INVALID_ROUTE",
            details=[
                {
                    "field": "destination_facility_id",
                    "issue": "Debe ser diferente a origin_facility_id.",
                }
            ],
        )

    requester_id = payload.get("requester_character_id")
    if requester_id is not None:
        if (
            not isinstance(requester_id, str)
            or store.get_by_id("characters", requester_id) is None
        ):
            raise NotFoundError(
                f"El personaje solicitante '{requester_id}' no existe.",
                code="CHARACTER_NOT_FOUND",
            )

    porter_id = payload.get("porter_character_id")
    if porter_id is not None:
        if not isinstance(porter_id, str) or store.get_by_id("characters", porter_id) is None:
            raise NotFoundError(
                f"El portador asignado '{porter_id}' no existe.",
                code="CHARACTER_NOT_FOUND",
            )

    hazards = payload["route_hazards"]
    if not isinstance(hazards, dict):
        raise BadRequestError(
            "El campo 'route_hazards' debe ser un objeto JSON.",
            details=[{"field": "route_hazards", "issue": "Objeto requerido."}],
        )
    timefall_risk = hazards.get("timefall_risk")
    bt_zone = hazards.get("bt_zone")
    mule_zone = hazards.get("mule_or_terrorist_zone")
    if timefall_risk not in VALID_TIMEFALL_RISKS:
        raise BusinessRuleError(
            "Valor inválido para 'route_hazards.timefall_risk'.",
            code="INVALID_HAZARDS",
            details=[{"field": "route_hazards.timefall_risk", "issue": "Permitidos: low, medium, high."}],
        )
    if not isinstance(bt_zone, bool) or not isinstance(mule_zone, bool):
        raise BadRequestError(
            "Los campos 'bt_zone' y 'mule_or_terrorist_zone' deben ser booleanos.",
            details=[{"field": "route_hazards", "issue": "Valores booleanos requeridos."}],
        )

    existing_orders = store.list_collection("orders")
    auto_id, auto_code = _next_order_identifiers(existing_orders)
    custom_id = payload.get("id")
    custom_code = payload.get("order_code")

    order_id = str(custom_id).strip() if custom_id else auto_id
    order_code = str(custom_code).strip() if custom_code else auto_code

    for existing in existing_orders:
        if existing["id"] == order_id or existing["order_code"] == order_code:
            raise ConflictError(
                f"Ya existe un pedido con id '{order_id}' o código '{order_code}'.",
                code="DUPLICATE_ORDER",
                details=[{"field": "order_code", "issue": "Identificador o código duplicado."}],
            )

    new_order = {
        "id": order_id,
        "order_code": order_code,
        "title": title,
        "description": description,
        "type": order_type,
        "cargo_weight_kg": round(float(weight), 2),
        "cargo_units": units,
        "fragility": fragility,
        "origin_facility_id": origin_id,
        "destination_facility_id": destination_id,
        "region": region,
        "requester_character_id": requester_id,
        "porter_character_id": porter_id,
        "route_hazards": {
            "timefall_risk": timefall_risk,
            "bt_zone": bt_zone,
            "mule_or_terrorist_zone": mule_zone,
        },
        "status": "pending",
        "damage_percent": 0,
        "likes": 0,
        "rank": None,
        "created_at": _utc_now_iso(),
        "delivered_at": None,
    }
    return store.insert_item("orders", new_order)


def update_order(order_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Actualiza estado, daño o portador y calcula automáticamente el rango (Regla 5.2)."""
    current = get_order_by_id(order_id)
    if not payload:
        raise BadRequestError(
            "Debe enviar al menos un campo para actualizar el pedido.",
            details=[{"field": "body", "issue": "Objeto de actualización vacío."}],
        )

    updates: dict[str, Any] = {}

    if "porter_character_id" in payload:
        porter_id = payload["porter_character_id"]
        if porter_id is not None:
            if not isinstance(porter_id, str) or store.get_by_id("characters", porter_id) is None:
                raise NotFoundError(
                    f"El portador '{porter_id}' no existe.",
                    code="CHARACTER_NOT_FOUND",
                )
        updates["porter_character_id"] = porter_id

    resulting_damage = current["damage_percent"]
    if "damage_percent" in payload:
        raw_damage = payload["damage_percent"]
        if not _is_number(raw_damage):
            raise BadRequestError(
                "El campo 'damage_percent' debe ser numérico.",
                details=[{"field": "damage_percent", "issue": "Se esperaba un número."}],
            )
        damage_val = round(float(raw_damage), 2)
        if damage_val < 0 or damage_val > 100:
            raise BusinessRuleError(
                "El porcentaje de daño debe estar entre 0 y 100.",
                code="INVALID_DAMAGE_PERCENT",
                details=[{"field": "damage_percent", "issue": "Rango permitido: 0 a 100."}],
            )
        if damage_val.is_integer():
            resulting_damage = int(damage_val)
        else:
            resulting_damage = damage_val
        updates["damage_percent"] = resulting_damage

    resulting_status = current["status"]
    if "status" in payload:
        new_status = payload["status"]
        if new_status not in VALID_ORDER_STATUSES:
            raise BusinessRuleError(
                f"Estado de pedido inválido: '{new_status}'.",
                code="INVALID_ORDER_STATUS",
                details=[
                    {
                        "field": "status",
                        "issue": f"Permitidos: {', '.join(sorted(VALID_ORDER_STATUSES))}.",
                    }
                ],
            )
        resulting_status = new_status
        updates["status"] = new_status

    manual_rank_supplied = "rank" in payload and payload["rank"] is not None
    if manual_rank_supplied:
        manual_rank = payload["rank"]
        if manual_rank not in VALID_RANKS:
            raise BusinessRuleError(
                f"Calificación inválida: '{manual_rank}'.",
                code="INVALID_RANK",
                details=[
                    {
                        "field": "rank",
                        "issue": f"Permitidos: {', '.join(sorted(VALID_RANKS))}.",
                    }
                ],
            )
        updates["rank"] = manual_rank

    if resulting_status == "delivered":
        if current["delivered_at"] is None:
            updates["delivered_at"] = _utc_now_iso()
        if not manual_rank_supplied:
            updates["rank"] = calculate_delivery_rank(
                damage_percent=float(resulting_damage),
                order_type=current["type"],
                bt_zone=current["route_hazards"]["bt_zone"],
            )
    elif resulting_status == "failed":
        updates["rank"] = None
        updates["delivered_at"] = None

    updated = store.update_item("orders", order_id, updates)
    assert updated is not None
    return updated


def send_likes_to_order(order_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Suma Likes a un pedido entregado bajo el Social Strand System (Regla 5.3)."""
    order = get_order_by_id(order_id)
    if order["status"] != "delivered":
        raise BusinessRuleError(
            "Solo se pueden enviar Likes a pedidos con estado 'delivered'.",
            code="ORDER_NOT_DELIVERED",
        )

    raw_amount = payload.get("amount", 1)
    if not _is_int(raw_amount) or raw_amount < 1 or raw_amount > 100:
        raise BusinessRuleError(
            "La cantidad de Likes debe ser un número entero entre 1 y 100.",
            code="INVALID_LIKE_AMOUNT",
            details=[{"field": "amount", "issue": "Rango entero permitido: 1 a 100."}],
        )

    new_total = order["likes"] + raw_amount
    store.update_item("orders", order_id, {"likes": new_total})
    return {
        "id": order["id"],
        "order_code": order["order_code"],
        "status": order["status"],
        "likes_added": raw_amount,
        "total_likes": new_total,
        "rank": order["rank"],
    }


def delete_order(order_id: str) -> dict[str, Any]:
    """Cancela y elimina un pedido de la terminal Bridges."""
    removed = store.delete_item("orders", order_id)
    if removed is None:
        raise NotFoundError(
            f"No se encontró el pedido con id '{order_id}'.",
            code="ORDER_NOT_FOUND",
        )
    return {
        "deleted": True,
        "id": removed["id"],
        "order_code": removed["order_code"],
        "message": "Pedido cancelado y eliminado correctamente de la terminal Bridges.",
    }
