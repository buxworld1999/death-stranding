"""Jerarquía de excepciones de dominio mapeadas a códigos HTTP REST."""

from __future__ import annotations

from typing import Any


class ApiError(Exception):
    """Excepción base controlada para respuestas de error uniformes."""

    status_code: int = 400
    default_code: str = "API_ERROR"

    def __init__(
        self,
        message: str,
        code: str | None = None,
        details: list[dict[str, Any]] | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code
        self.details = details if details is not None else []
        if status_code is not None:
            self.status_code = status_code


class BadRequestError(ApiError):
    """Error 400: JSON mal formado, parámetros inválidos o tipos incorrectos."""

    status_code = 400
    default_code = "BAD_REQUEST"


class NotFoundError(ApiError):
    """Error 404: Recurso o clave foránea inexistente."""

    status_code = 404
    default_code = "RESOURCE_NOT_FOUND"


class ConflictError(ApiError):
    """Error 409: Conflicto de unicidad en identificadores o códigos."""

    status_code = 409
    default_code = "RESOURCE_CONFLICT"


class BusinessRuleError(ApiError):
    """Error 422: Violación de una regla de negocio del dominio."""

    status_code = 422
    default_code = "UNPROCESSABLE_ENTITY"
