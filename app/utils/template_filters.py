"""Filtros personalizados y procesadores de contexto para plantillas Jinja2."""

from __future__ import annotations

from typing import Any

from flask import Flask

REGION_LABELS: dict[str, str] = {
    "eastern": "Región Este",
    "central": "Región Central",
    "western": "Región Oeste",
    "multiple": "Múltiples Regiones",
}

FACILITY_TYPE_LABELS: dict[str, str] = {
    "knot_city": "Ciudad Knot",
    "distro_center": "Centro de Distribución",
    "prepper": "Prepper / Refugio",
    "waystation": "Estación de Paso",
}

ORDER_TYPE_LABELS: dict[str, str] = {
    "story": "Historia (Sam)",
    "standard": "Estándar",
    "urgent": "Urgente",
    "recovery": "Recuperación",
}

ORDER_STATUS_LABELS: dict[str, str] = {
    "pending": "Pendiente",
    "in_transit": "En tránsito",
    "delivered": "Entregado",
    "failed": "Fallido",
}

FRAGILITY_LABELS: dict[str, str] = {
    "low": "Baja",
    "medium": "Media",
    "high": "Alta",
    "extreme": "Extrema",
}

EQUIPMENT_CATEGORY_LABELS: dict[str, str] = {
    "exoskeleton": "Exoesqueleto",
    "hematic_weapon": "Arma Hemática",
    "non_lethal_weapon": "Arma No Letal",
    "tool": "Herramienta / PCC",
    "vehicle": "Vehículo",
}

THREAT_CATEGORY_LABELS: dict[str, str] = {
    "bt_gazer": "BT Acechador (Gazer)",
    "bt_catcher": "BT Cazador (Catcher)",
    "bt_boss": "BT Coloso / Jefe",
    "mule": "MULA (MULE)",
    "homo_demens": "Terrorista Homo Demens",
}

DANGER_LEVEL_LABELS: dict[str, str] = {
    "low": "Bajo",
    "medium": "Medio",
    "high": "Alto",
    "extreme": "Extremo",
}


def register_jinja_helpers(app: Flask) -> None:
    """Registra filtros de formato y variables globales para todas las vistas Jinja2."""

    @app.template_filter("region_es")
    def region_es(value: str | None) -> str:
        return REGION_LABELS.get(value or "", value or "Desconocida")

    @app.template_filter("facility_type_es")
    def facility_type_es(value: str | None) -> str:
        return FACILITY_TYPE_LABELS.get(value or "", value or "Instalación")

    @app.template_filter("order_type_es")
    def order_type_es(value: str | None) -> str:
        return ORDER_TYPE_LABELS.get(value or "", value or "Pedido")

    @app.template_filter("status_es")
    def status_es(value: str | None) -> str:
        return ORDER_STATUS_LABELS.get(value or "", value or "Sin estado")

    @app.template_filter("fragility_es")
    def fragility_es(value: str | None) -> str:
        return FRAGILITY_LABELS.get(value or "", value or "Normal")

    @app.template_filter("category_es")
    def category_es(value: str | None) -> str:
        return EQUIPMENT_CATEGORY_LABELS.get(value or "", value or "Equipo")

    @app.template_filter("threat_category_es")
    def threat_category_es(value: str | None) -> str:
        return THREAT_CATEGORY_LABELS.get(value or "", value or "Amenaza")

    @app.template_filter("danger_es")
    def danger_es(value: str | None) -> str:
        return DANGER_LEVEL_LABELS.get(value or "", value or "Desconocido")

    @app.template_filter("kg")
    def format_kg(value: float | int | None) -> str:
        if value is None:
            return "N/A"
        return f"{float(value):.1f} kg"

    @app.context_processor
    def inject_chiral_summary() -> dict[str, Any]:
        """Inyecta el estado vivo de la Red Quiral en la barra superior y pie de página."""
        from app.services import stats_service

        stats = stats_service.get_uca_stats()
        return {
            "global_uca_stats": stats,
            "region_labels": REGION_LABELS,
            "facility_type_labels": FACILITY_TYPE_LABELS,
            "order_type_labels": ORDER_TYPE_LABELS,
            "order_status_labels": ORDER_STATUS_LABELS,
            "fragility_labels": FRAGILITY_LABELS,
            "equipment_category_labels": EQUIPMENT_CATEGORY_LABELS,
            "threat_category_labels": THREAT_CATEGORY_LABELS,
            "danger_level_labels": DANGER_LEVEL_LABELS,
        }
