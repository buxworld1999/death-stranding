"""Servicio de negocio para equipamiento, herramientas, armas y vehículos."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.extensions import store
from app.utils.exceptions import (
    BadRequestError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)

VALID_EQUIPMENT_CATEGORIES = {
    "exoskeleton",
    "hematic_weapon",
    "non_lethal_weapon",
    "tool",
    "vehicle",
}
VALID_LEVELS = {1, 2, 3}


def _is_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def _is_int(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)


def _slugify_equipment_id(name: str, existing_ids: set[str]) -> str:
    normalized = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-") or "item"
    candidate = f"eq-{slug}"
    counter = 2
    while candidate in existing_ids:
        candidate = f"eq-{slug}-{counter}"
        counter += 1
    return candidate


def list_equipment(
    category: str | None = None,
    level: int | None = None,
    is_directors_cut: bool | None = None,
    unlock_facility_id: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Lista equipamiento y vehículos filtrando por categoría, nivel y Director's Cut."""
    items = store.list_collection("equipment")
    if category:
        items = [eq for eq in items if eq["category"] == category]
    if level is not None:
        items = [eq for eq in items if eq["level"] == level]
    if is_directors_cut is not None:
        items = [eq for eq in items if eq["is_directors_cut"] is is_directors_cut]
    if unlock_facility_id:
        items = [eq for eq in items if eq["unlock_facility_id"] == unlock_facility_id]
    if search:
        term = search.strip().lower()
        items = [
            eq
            for eq in items
            if term in eq["name"].lower() or term in eq["description"].lower()
        ]
    return items


def get_equipment_by_id(equipment_id: str) -> dict[str, Any]:
    """Obtiene un equipo o vehículo por su ID o lanza 404."""
    item = store.get_by_id("equipment", equipment_id)
    if item is None:
        raise NotFoundError(
            f"No se encontró el equipamiento o vehículo con id '{equipment_id}'.",
            code="EQUIPMENT_NOT_FOUND",
        )
    return item


def create_equipment(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida y registra un nuevo equipo o vehículo en el catálogo (Regla 5.5)."""
    required_fields = [
        "name",
        "category",
        "level",
        "battery_or_ammo",
        "unlock_facility_id",
        "unlock_connection_level",
        "is_directors_cut",
        "description",
    ]
    missing = [f for f in required_fields if f not in payload]
    if missing:
        raise BadRequestError(
            f"Faltan campos obligatorios: {', '.join(missing)}.",
            details=[{"field": f, "issue": "Campo obligatorio ausente."} for f in missing],
        )

    name = str(payload["name"]).strip() if isinstance(payload["name"], str) else ""
    battery = (
        str(payload["battery_or_ammo"]).strip()
        if isinstance(payload["battery_or_ammo"], str)
        else ""
    )
    description = (
        str(payload["description"]).strip() if isinstance(payload["description"], str) else ""
    )
    if not name or not battery or not description:
        raise BadRequestError(
            "Los campos 'name', 'battery_or_ammo' y 'description' deben ser textos no vacíos.",
            details=[{"field": "name", "issue": "Texto obligatorio."}],
        )

    category = payload["category"]
    if category not in VALID_EQUIPMENT_CATEGORIES:
        raise BusinessRuleError(
            f"Categoría de equipamiento inválida: '{category}'.",
            code="INVALID_EQUIPMENT_CATEGORY",
            details=[
                {
                    "field": "category",
                    "issue": f"Permitidos: {', '.join(sorted(VALID_EQUIPMENT_CATEGORIES))}.",
                }
            ],
        )

    unlock_facility_id = payload["unlock_facility_id"]
    if (
        not isinstance(unlock_facility_id, str)
        or store.get_by_id("facilities", unlock_facility_id) is None
    ):
        raise NotFoundError(
            f"La instalación de desbloqueo '{unlock_facility_id}' no existe.",
            code="FACILITY_NOT_FOUND",
        )

    level = payload["level"]
    if not _is_int(level) or level not in VALID_LEVELS:
        raise BusinessRuleError(
            "El nivel tecnológico 'level' debe ser 1, 2 o 3.",
            code="INVALID_EQUIPMENT_LEVEL",
            details=[{"field": "level", "issue": "Valores permitidos: 1, 2, 3."}],
        )

    unlock_level = payload["unlock_connection_level"]
    if not _is_number(unlock_level) or float(unlock_level) < 1.0 or float(unlock_level) > 5.0:
        raise BusinessRuleError(
            "El campo 'unlock_connection_level' debe estar entre 1.0 y 5.0.",
            code="INVALID_UNLOCK_LEVEL",
            details=[{"field": "unlock_connection_level", "issue": "Rango permitido: 1.0 a 5.0."}],
        )

    is_dc = payload["is_directors_cut"]
    if not isinstance(is_dc, bool):
        raise BadRequestError(
            "El campo 'is_directors_cut' debe ser booleano.",
            details=[{"field": "is_directors_cut", "issue": "Se esperaba true o false."}],
        )

    raw_weight = payload.get("weight_kg")
    raw_capacity = payload.get("cargo_capacity_kg")

    if category == "vehicle":
        if not _is_number(raw_capacity) or float(raw_capacity) <= 0:
            raise BusinessRuleError(
                "Para la categoría 'vehicle', 'cargo_capacity_kg' es obligatorio y mayor que 0.",
                code="INVALID_VEHICLE_CAPACITY",
                details=[{"field": "cargo_capacity_kg", "issue": "Requerido > 0 en vehículos."}],
            )
        if raw_weight is not None and (not _is_number(raw_weight) or float(raw_weight) <= 0):
            raise BusinessRuleError(
                "Si se indica 'weight_kg' en un vehículo, debe ser mayor que 0 o null.",
                code="INVALID_EQUIPMENT_WEIGHT",
            )
    else:
        if not _is_number(raw_weight) or float(raw_weight) <= 0:
            raise BusinessRuleError(
                f"Para la categoría '{category}', 'weight_kg' es obligatorio y mayor que 0.",
                code="INVALID_EQUIPMENT_WEIGHT",
                details=[{"field": "weight_kg", "issue": "Requerido > 0 para equipo."}],
            )
        if raw_capacity is not None and (not _is_number(raw_capacity) or float(raw_capacity) <= 0):
            raise BusinessRuleError(
                "Si se especifica 'cargo_capacity_kg', debe ser mayor que 0 o null.",
                code="INVALID_CARGO_CAPACITY",
            )

    existing_items = store.list_collection("equipment")
    existing_ids = {item["id"] for item in existing_items}

    custom_id = payload.get("id")
    if custom_id:
        item_id = str(custom_id).strip()
        if item_id in existing_ids:
            raise ConflictError(
                f"Ya existe un equipo o vehículo con id '{item_id}'.",
                code="DUPLICATE_EQUIPMENT",
            )
    else:
        item_id = _slugify_equipment_id(name, existing_ids)

    new_item = {
        "id": item_id,
        "name": name,
        "category": category,
        "level": level,
        "weight_kg": round(float(raw_weight), 2) if raw_weight is not None else None,
        "cargo_capacity_kg": round(float(raw_capacity), 2) if raw_capacity is not None else None,
        "battery_or_ammo": battery,
        "unlock_facility_id": unlock_facility_id,
        "unlock_connection_level": round(float(unlock_level), 2),
        "is_directors_cut": is_dc,
        "description": description,
    }
    return store.insert_item("equipment", new_item)
