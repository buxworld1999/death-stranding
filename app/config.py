"""Configuración por entornos para la aplicación Flask."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Configuración base compartida."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "uca-chiral-network-dev-key-2026")
    SEED_FILE_PATH: Path = BASE_DIR / "data" / "seed.json"
    JSON_AS_ASCII: bool = False
    JSON_SORT_KEYS: bool = False
    DEFAULT_PAGE: int = 1
    DEFAULT_LIMIT: int = 10
    MAX_LIMIT: int = 50


class DevelopmentConfig(Config):
    """Configuración para desarrollo local."""

    DEBUG: bool = True
    TESTING: bool = False


class TestingConfig(Config):
    """Configuración aislada para ejecución de pruebas con pytest."""

    DEBUG: bool = False
    TESTING: bool = True


CONFIG_BY_NAME: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
