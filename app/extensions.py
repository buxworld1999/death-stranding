"""Instancias compartidas inicializadas mediante Application Factory."""

from __future__ import annotations

from app.repositories.chiral_store import ChiralDataStore

store = ChiralDataStore()
