"""Application Factory de Flask para Death Stranding — UCA Chiral Network API & Web."""

from __future__ import annotations

from flask import Flask, Response, render_template, request
from werkzeug.exceptions import HTTPException

from app.api import register_api_blueprints
from app.config import CONFIG_BY_NAME
from app.extensions import store
from app.utils.exceptions import ApiError
from app.utils.responses import error_response
from app.utils.template_filters import register_jinja_helpers
from app.web import register_web_blueprints


def _is_api_request() -> bool:
    return request.path.startswith("/api/")


def register_error_handlers(app: Flask) -> None:
    """Registra manejadores centralizados diferenciando rutas API JSON y vistas Jinja2."""

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError) -> tuple[Response | str, int]:
        if _is_api_request():
            return error_response(
                code=err.code,
                message=err.message,
                status_code=err.status_code,
                details=err.details,
            )
        template = "errors/404.html" if err.status_code == 404 else "errors/500.html"
        return (
            render_template(
                template,
                error_code=err.status_code,
                error_title=err.code,
                error_message=err.message,
            ),
            err.status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(_err: HTTPException) -> tuple[Response | str, int]:
        if _is_api_request():
            return error_response(
                code="ENDPOINT_NOT_FOUND",
                message=f"La ruta '{request.path}' no existe en la API v1.",
                status_code=404,
            )
        return (
            render_template(
                "errors/404.html",
                error_code=404,
                error_title="SEÑAL QUIRAL NO ENCONTRADA",
                error_message=f"No se localizó ningún nodo en la ruta '{request.path}'.",
            ),
            404,
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(_err: HTTPException) -> tuple[Response | str, int]:
        if _is_api_request():
            return error_response(
                code="METHOD_NOT_ALLOWED",
                message=f"El método {request.method} no está permitido en '{request.path}'.",
                status_code=405,
            )
        return (
            render_template(
                "errors/500.html",
                error_code=405,
                error_title="MÉTODO NO PERMITIDO",
                error_message="La operación solicitada no es válida para esta vista.",
            ),
            405,
        )

    @app.errorhandler(500)
    def handle_internal_error(_err: Exception) -> tuple[Response | str, int]:
        if _is_api_request():
            return error_response(
                code="INTERNAL_SERVER_ERROR",
                message="Error inesperado en la terminal central de Bridges.",
                status_code=500,
            )
        return (
            render_template(
                "errors/500.html",
                error_code=500,
                error_title="INTERRUPCIÓN EN LA RED QUIRAL",
                error_message="Se produjo un error inesperado al procesar la solicitud.",
            ),
            500,
        )


def create_app(config_name: str = "default") -> Flask:
    """Crea y configura una instancia modular de la aplicación Flask."""
    app = Flask(__name__)
    config_cls = CONFIG_BY_NAME.get(config_name, CONFIG_BY_NAME["default"])
    app.config.from_object(config_cls)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.url_map.strict_slashes = False

    store.init_app(app)
    register_jinja_helpers(app)
    register_api_blueprints(app)
    register_web_blueprints(app)
    register_error_handlers(app)

    return app
