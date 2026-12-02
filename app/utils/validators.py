"""Validadores reutilizables para query params y cuerpos JSON de Flask."""

from __future__ import annotations

from typing import Any, Mapping

from flask import current_app, request
from werkzeug.exceptions import BadRequest

from app.utils.exceptions import BadRequestError


def parse_pagination(args: Mapping[str, str]) -> tuple[int, int]:
    """Extrae y valida los parámetros estándar page y limit."""
    default_page = current_app.config.get("DEFAULT_PAGE", 1)
    default_limit = current_app.config.get("DEFAULT_LIMIT", 10)
    max_limit = current_app.config.get("MAX_LIMIT", 50)

    raw_page = args.get("page")
    raw_limit = args.get("limit")

    try:
        page = int(raw_page) if raw_page not in (None, "") else default_page
    except ValueError as exc:
        raise BadRequestError(
            "El parámetro 'page' debe ser un número entero válido.",
            details=[{"field": "page", "issue": "Se esperaba un entero >= 1."}],
        ) from exc

    try:
        limit = int(raw_limit) if raw_limit not in (None, "") else default_limit
    except ValueError as exc:
        raise BadRequestError(
            "El parámetro 'limit' debe ser un número entero válido.",
            details=[{"field": "limit", "issue": f"Se esperaba un entero entre 1 y {max_limit}."}],
        ) from exc

    if page < 1:
        raise BadRequestError(
            "El parámetro 'page' debe ser mayor o igual a 1.",
            details=[{"field": "page", "issue": "Valor mínimo permitido: 1."}],
        )
    if limit < 1 or limit > max_limit:
        raise BadRequestError(
            f"El parámetro 'limit' debe estar entre 1 y {max_limit}.",
            details=[{"field": "limit", "issue": f"Rango permitido: 1 a {max_limit}."}],
        )

    return page, limit


def parse_bool_param(args: Mapping[str, str], name: str) -> bool | None:
    """Convierte un query param booleano ('true'/'false') o retorna None si se omite."""
    raw = args.get(name)
    if raw is None or raw == "":
        return None
    lowered = raw.strip().lower()
    if lowered in {"true", "1"}:
        return True
    if lowered in {"false", "0"}:
        return False
    raise BadRequestError(
        f"El parámetro '{name}' debe ser booleano ('true' o 'false').",
        details=[{"field": name, "issue": "Valores aceptados: true, false."}],
    )


def parse_int_param(
    args: Mapping[str, str],
    name: str,
    allowed: set[int] | None = None,
) -> int | None:
    """Convierte un query param entero opcional y verifica valores permitidos."""
    raw = args.get(name)
    if raw is None or raw == "":
        return None
    try:
        value = int(raw)
    except ValueError as exc:
        raise BadRequestError(
            f"El parámetro '{name}' debe ser un número entero.",
            details=[{"field": name, "issue": "Formato entero inválido."}],
        ) from exc

    if allowed is not None and value not in allowed:
        allowed_str = ", ".join(str(v) for v in sorted(allowed))
        raise BadRequestError(
            f"Valor inválido para '{name}'. Permitidos: {allowed_str}.",
            details=[{"field": name, "issue": f"Permitidos: {allowed_str}."}],
        )
    return value


def parse_enum_param(
    args: Mapping[str, str],
    name: str,
    allowed: set[str],
    default: str | None = None,
) -> str | None:
    """Valida que un query param pertenezca a un conjunto cerrado de cadenas."""
    raw = args.get(name)
    if raw is None or raw == "":
        return default
    if raw not in allowed:
        allowed_str = ", ".join(sorted(allowed))
        raise BadRequestError(
            f"Valor inválido para el parámetro '{name}': '{raw}'.",
            details=[{"field": name, "issue": f"Valores permitidos: {allowed_str}."}],
        )
    return raw


def require_json_object(allow_empty: bool = False) -> dict[str, Any]:
    """Obtiene y valida un objeto JSON desde el cuerpo de la petición HTTP."""
    if not request.data or not request.data.strip():
        if allow_empty:
            return {}
        raise BadRequestError(
            "Se requiere un cuerpo JSON válido en la solicitud.",
            details=[{"field": "body", "issue": "El cuerpo de la petición está vacío."}],
        )
    try:
        payload = request.get_json(force=True, silent=False)
    except BadRequest as exc:
        raise BadRequestError(
            "El cuerpo de la solicitud no contiene un JSON válido.",
            details=[{"field": "body", "issue": "Error de sintaxis JSON."}],
        ) from exc

    if not isinstance(payload, dict):
        raise BadRequestError(
            "El cuerpo JSON debe ser un objeto clave-valor.",
            details=[{"field": "body", "issue": "Se esperaba un objeto JSON {}."}],
        )
    return payload
