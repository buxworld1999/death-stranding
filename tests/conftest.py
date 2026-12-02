"""Fixtures de pytest para probar los 22 endpoints API y vistas Jinja2 en aislamiento."""

from __future__ import annotations

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.extensions import store


@pytest.fixture()
def app() -> Flask:
    flask_app = create_app("testing")
    store.reload()
    return flask_app


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    return app.test_client()
