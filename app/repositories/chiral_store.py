"""Repositorio en memoria inicializado desde data/seed.json."""

from __future__ import annotations

import copy
import json
import threading
from pathlib import Path
from typing import Any

from flask import Flask


class ChiralDataStore:
    """Almacén seguro en memoria para las entidades de la Red Quiral."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._seed_path: Path | None = None
        self._data: dict[str, Any] = {}

    def init_app(self, app: Flask) -> None:
        """Vincula el almacén a la configuración de la instancia Flask y carga seed.json."""
        seed_path = Path(app.config["SEED_FILE_PATH"])
        self._seed_path = seed_path
        self.reload()

    def reload(self) -> None:
        """Recarga el estado inicial íntegro desde el archivo semilla JSON."""
        if self._seed_path is None:
            raise RuntimeError("ChiralDataStore no ha sido inicializado con init_app().")
        raw_text = self._seed_path.read_text(encoding="utf-8")
        parsed = json.loads(raw_text)
        with self._lock:
            self._data = copy.deepcopy(parsed)

    def get_game(self) -> dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._data["game"])

    def list_collection(self, collection_name: str) -> list[dict[str, Any]]:
        with self._lock:
            return copy.deepcopy(self._data[collection_name])

    def get_by_id(self, collection_name: str, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            for item in self._data[collection_name]:
                if item["id"] == item_id:
                    return copy.deepcopy(item)
            return None

    def insert_item(self, collection_name: str, item: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            stored = copy.deepcopy(item)
            self._data[collection_name].append(stored)
            return copy.deepcopy(stored)

    def update_item(
        self,
        collection_name: str,
        item_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        with self._lock:
            for item in self._data[collection_name]:
                if item["id"] == item_id:
                    item.update(copy.deepcopy(updates))
                    return copy.deepcopy(item)
            return None

    def delete_item(self, collection_name: str, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            items = self._data[collection_name]
            for index, item in enumerate(items):
                if item["id"] == item_id:
                    removed = items.pop(index)
                    return copy.deepcopy(removed)
            return None
