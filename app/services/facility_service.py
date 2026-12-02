"""Servicio de negocio para instalaciones de la UCA y conexión a la Red Quiral."""

from __future__ import annotations

from typing import Any

from app.extensions import store
from app.utils.exceptions import BadRequestError, BusinessRuleError, NotFoundError

VALID_REGIONS = {"eastern", "central", "western"}
VALID_FACILITY_TYPES = {"knot_city", "distro_center", "prepper", "waystation"}
VALID_DIRECTIONS = {"origin", "destination", "all"}


def _is_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def list_facilities(
    region: str | None = None,
    facility_type: str | None = None,
    connected: bool | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Lista instalaciones filtrando por región, tipo, estado quiral y búsqueda."""
    facilities = store.list_collection("facilities")
    if region:
        facilities = [f for f in facilities if f["region"] == region]
    if facility_type:
        facilities = [f for f in facilities if f["type"] == facility_type]
    if connected is not None:
        facilities = [f for f in facilities if f["chiral_network_connected"] is connected]
    if search:
        term = search.strip().lower()
        facilities = [
            f
            for f in facilities
            if term in f["name"].lower() or term in f["contact_name"].lower()
        ]
    return facilities


def get_facility_by_id(facility_id: str) -> dict[str, Any]:
    """Obtiene una instalación por su identificador o lanza 404."""
    facility = store.get_by_id("facilities", facility_id)
    if facility is None:
        raise NotFoundError(
            f"No se encontró la instalación con id '{facility_id}'.",
            code="FACILITY_NOT_FOUND",
        )
    return facility


def list_orders_for_facility(
    facility_id: str,
    direction: str = "all",
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Lista los pedidos que salen o llegan a una instalación."""
    get_facility_by_id(facility_id)
    orders = store.list_collection("orders")

    if direction == "origin":
        filtered = [o for o in orders if o["origin_facility_id"] == facility_id]
    elif direction == "destination":
        filtered = [o for o in orders if o["destination_facility_id"] == facility_id]
    else:
        filtered = [
            o
            for o in orders
            if o["origin_facility_id"] == facility_id
            or o["destination_facility_id"] == facility_id
        ]

    if status:
        filtered = [o for o in filtered if o["status"] == status]

    return filtered


def update_facility_connection(
    facility_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Actualiza el nivel de conexión (0.0-5.0) y estado en la Red Quiral (Regla 5.4)."""
    facility = get_facility_by_id(facility_id)

    if "connection_level" not in payload and "chiral_network_connected" not in payload:
        raise BadRequestError(
            "Debe proporcionar al menos 'connection_level' o 'chiral_network_connected'.",
            details=[
                {
                    "field": "connection_level",
                    "issue": "Se requiere al menos un campo de actualización.",
                }
            ],
        )

    new_level = facility["connection_level"]
    if "connection_level" in payload:
        raw_level = payload["connection_level"]
        if not _is_number(raw_level):
            raise BadRequestError(
                "El campo 'connection_level' debe ser numérico.",
                details=[{"field": "connection_level", "issue": "Tipo numérico requerido."}],
            )
        level_float = round(float(raw_level), 2)
        if level_float < 0.0 or level_float > 5.0:
            raise BusinessRuleError(
                "El nivel de conexión debe estar comprendido entre 0.0 y 5.0 estrellas.",
                code="INVALID_CONNECTION_LEVEL",
                details=[
                    {
                        "field": "connection_level",
                        "issue": "Valor fuera de rango permitido (0.0 - 5.0).",
                    }
                ],
            )
        new_level = level_float

    new_connected = facility["chiral_network_connected"]
    if "chiral_network_connected" in payload:
        raw_connected = payload["chiral_network_connected"]
        if not isinstance(raw_connected, bool):
            raise BadRequestError(
                "El campo 'chiral_network_connected' debe ser booleano.",
                details=[
                    {
                        "field": "chiral_network_connected",
                        "issue": "Se esperaba true o false.",
                    }
                ],
            )
        new_connected = raw_connected

    if new_level >= 1.0:
        new_connected = True

    updated = store.update_item(
        "facilities",
        facility_id,
        {
            "connection_level": new_level,
            "chiral_network_connected": new_connected,
        },
    )
    assert updated is not None
    return updated
