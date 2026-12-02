"""Servicio de cálculo en tiempo real de estadísticas globales de la UCA."""

from __future__ import annotations

from typing import Any

from app.extensions import store

REGIONS_ORDER = ("eastern", "central", "western")


def _coverage(connected: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((connected / total) * 100, 2)


def get_uca_stats() -> dict[str, Any]:
    """Calcula dinámicamente UcaStats sobre el estado actual de todas las colecciones."""
    facilities = store.list_collection("facilities")
    orders = store.list_collection("orders")
    episodes = store.list_collection("episodes")
    characters = store.list_collection("characters")
    equipment = store.list_collection("equipment")
    threats = store.list_collection("threats")

    total_facilities = len(facilities)
    connected_facilities = sum(1 for f in facilities if f["chiral_network_connected"])

    by_region: dict[str, dict[str, int | float]] = {}
    for reg in REGIONS_ORDER:
        reg_facilities = [f for f in facilities if f["region"] == reg]
        reg_total = len(reg_facilities)
        reg_connected = sum(1 for f in reg_facilities if f["chiral_network_connected"])
        by_region[reg] = {
            "connected": reg_connected,
            "total": reg_total,
            "coverage_percent": _coverage(reg_connected, reg_total),
        }

    delivered_orders = [o for o in orders if o["status"] == "delivered"]
    total_weight_delivered = round(
        sum(float(o["cargo_weight_kg"]) for o in delivered_orders),
        2,
    )
    total_likes = sum(int(o["likes"]) for o in orders)
    s_or_lol_count = sum(1 for o in orders if o["rank"] in {"S", "LoL"})

    return {
        "chiral_network": {
            "connected_facilities": connected_facilities,
            "total_facilities": total_facilities,
            "coverage_percent": _coverage(connected_facilities, total_facilities),
            "by_region": by_region,
        },
        "orders_summary": {
            "total": len(orders),
            "pending": sum(1 for o in orders if o["status"] == "pending"),
            "in_transit": sum(1 for o in orders if o["status"] == "in_transit"),
            "delivered": len(delivered_orders),
            "failed": sum(1 for o in orders if o["status"] == "failed"),
            "total_cargo_weight_kg_delivered": total_weight_delivered,
            "total_likes": total_likes,
            "s_or_lol_rank_count": s_or_lol_count,
        },
        "catalog_counts": {
            "episodes": len(episodes),
            "characters": len(characters),
            "facilities": total_facilities,
            "equipment_and_vehicles": len(equipment),
            "threats": len(threats),
        },
    }
