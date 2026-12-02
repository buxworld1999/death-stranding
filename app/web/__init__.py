"""Registro modular de los 6 Blueprints Web renderizados con Jinja2."""

from __future__ import annotations

from flask import Flask

from app.web.characters_routes import characters_web_bp
from app.web.dashboard_routes import dashboard_web_bp
from app.web.equipment_routes import equipment_web_bp
from app.web.facilities_routes import facilities_web_bp
from app.web.orders_routes import orders_web_bp
from app.web.threats_routes import threats_web_bp


def register_web_blueprints(app: Flask) -> None:
    """Registra todos los Blueprints de la interfaz SSR basada en Jinja2."""
    app.register_blueprint(dashboard_web_bp)
    app.register_blueprint(characters_web_bp)
    app.register_blueprint(facilities_web_bp)
    app.register_blueprint(orders_web_bp)
    app.register_blueprint(equipment_web_bp)
    app.register_blueprint(threats_web_bp)
