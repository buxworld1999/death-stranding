"""Endpoints REST del Módulo 7: Estadísticas Globales de la UCA (Endpoint 22)."""

from __future__ import annotations

from flask import Blueprint, Response

from app.services import stats_service
from app.utils.responses import success_response

stats_api_bp = Blueprint("stats_api", __name__, url_prefix="/api/v1/stats")


@stats_api_bp.get("/uca")
def get_uca_stats() -> tuple[Response, int]:
    """Endpoint 22: GET /api/v1/stats/uca."""
    return success_response(stats_service.get_uca_stats())
