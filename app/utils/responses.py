"""Constructores uniformes de respuestas JSON según la especificación v1."""

from __future__ import annotations

import math
from typing import Any

from flask import Response, jsonify


def paginate_items(
    items: list[dict[str, Any]],
    page: int = 1,
    limit: int = 10,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Recorta una colección en memoria y calcula sus metadatos de paginación."""
    total_items = len(items)
    total_pages = math.ceil(total_items / limit) if total_items > 0 else 0
    start = (page - 1) * limit
    end = start + limit
    sliced = items[start:end]
    meta = {
        "page": page,
        "limit": limit,
        "total_items": total_items,
        "total_pages": total_pages,
    }
    return sliced, meta


def success_response(data: Any, status_code: int = 200) -> tuple[Response, int]:
    """Construye la envolvente estándar para un recurso individual o acción."""
    return jsonify({"success": True, "data": data}), status_code


def paginated_response(
    items: list[dict[str, Any]],
    page: int = 1,
    limit: int = 10,
) -> tuple[Response, int]:
    """Construye la envolvente estándar con metadatos para colecciones paginadas."""
    sliced, meta = paginate_items(items, page=page, limit=limit)
    return jsonify({"success": True, "data": sliced, "meta": meta}), 200


def error_response(
    code: str,
    message: str,
    status_code: int = 400,
    details: list[dict[str, Any]] | None = None,
) -> tuple[Response, int]:
    """Construye la envolvente estándar para errores 4xx y 5xx."""
    payload = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details if details is not None else [],
        },
    }
    return jsonify(payload), status_code
