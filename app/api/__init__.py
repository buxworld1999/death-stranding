"""Registro modular de los 7 Blueprints de la API REST v1."""

from __future__ import annotations

from flask import Flask

from app.api.character_routes import characters_api_bp
from app.api.equipment_routes import equipment_api_bp
from app.api.facility_routes import facilities_api_bp
from app.api.game_routes import game_api_bp
from app.api.order_routes import orders_api_bp
from app.api.stats_routes import stats_api_bp
from app.api.threat_routes import threats_api_bp


def register_api_blueprints(app: Flask) -> None:
    """Registra todos los Blueprints JSON bajo el prefijo versionado /api/v1."""
    app.register_blueprint(game_api_bp)
    app.register_blueprint(characters_api_bp)
    app.register_blueprint(facilities_api_bp)
    app.register_blueprint(orders_api_bp)
    app.register_blueprint(equipment_api_bp)
    app.register_blueprint(threats_api_bp)
    app.register_blueprint(stats_api_bp)
