"""Pruebas de renderizado SSR con plantillas Jinja2, herencia y formularios web."""

from __future__ import annotations

import html as html_lib

import pytest
from flask.testing import FlaskClient


@pytest.mark.parametrize(
    "path,expected_text",
    [
        ("/", "Death Stranding Director's Cut"),
        ("/episodes", "Episodios de Death Stranding"),
        ("/episodes/ep-00", "Prólogo: Porter"),
        ("/api-explorer", "Catálogo de los 22 Endpoints REST JSON"),
        ("/characters", "Sam Porter Bridges"),
        ("/characters/char-sam", "El Hombre que Entrega"),
        ("/facilities", "Lake Knot City"),
        ("/facilities/fac-craftsman", "Calibrar Conexión Q-pid"),
        ("/orders", "Terminal de Pedidos y Entregas"),
        ("/orders/new", "Registrar Nuevo Pedido de Entrega"),
        ("/orders/ord-001", "Legend of Legends"),
        ("/equipment", "Esqueleto de potencia"),
        ("/equipment/new", "Registrar Nuevo Equipamiento o Vehículo"),
        ("/equipment/eq-roadster", "Roadster"),
        ("/threats", "Entes Varados (BTs), MULEs y Homo Demens"),
        ("/threats/thr-bt-whale", "Ballena Quiral de Higgs"),
    ],
)
def test_jinja2_views_render_with_base_inheritance(
    client: FlaskClient,
    path: str,
    expected_text: str,
) -> None:
    res = client.get(path)
    assert res.status_code == 200
    raw_html = res.get_data(as_text=True)
    rendered_text = html_lib.unescape(raw_html)
    # Verifica herencia de base.html, navbar parcial y context processor global
    assert "UCA Chiral Network Terminal" in rendered_text
    assert "chiral.css" in raw_html
    assert "Red Quiral:" in rendered_text
    assert expected_text in rendered_text


def test_web_workflows_orders_and_facility_connection(client: FlaskClient) -> None:
    # Conectar El Artesano mediante formulario web
    conn_res = client.post(
        "/facilities/fac-craftsman/connection",
        data={"connection_level": "3.5"},
        follow_redirects=True,
    )
    assert conn_res.status_code == 200
    assert "CONECTADA" in conn_res.get_data(as_text=True)

    # Crear pedido desde formulario web
    create_res = client.post(
        "/orders/new",
        data={
            "title": "Envío web de resinas quirales",
            "description": "Prueba funcional desde plantilla Jinja2.",
            "type": "urgent",
            "cargo_weight_kg": "25.0",
            "cargo_units": "2",
            "fragility": "high",
            "origin_facility_id": "fac-capital-knot",
            "destination_facility_id": "fac-port-knot",
            "region": "eastern",
            "requester_character_id": "char-deadman",
            "porter_character_id": "char-sam",
            "timefall_risk": "high",
            "bt_zone": "on",
        },
        follow_redirects=True,
    )
    assert create_res.status_code == 200
    assert "ORD-005" in create_res.get_data(as_text=True)

    # Entregar pedido recién creado y verificar rango LoL en HTML
    deliver_res = client.post(
        "/orders/ord-005/update",
        data={"status": "delivered", "damage_percent": "0", "porter_character_id": "char-sam"},
        follow_redirects=True,
    )
    assert deliver_res.status_code == 200
    assert "Legend of Legends" in deliver_res.get_data(as_text=True)

    # Enviar Likes desde vista detalle
    like_res = client.post(
        "/orders/ord-005/like",
        data={"amount": "40"},
        follow_redirects=True,
    )
    assert like_res.status_code == 200
    assert "+40 Likes" in like_res.get_data(as_text=True)


def test_web_404_renders_custom_jinja_template(client: FlaskClient) -> None:
    res = client.get("/characters/no-existe")
    assert res.status_code == 404
    html = res.get_data(as_text=True)
    assert "UCA Chiral Network Terminal" in html
    assert "CHARACTER_NOT_FOUND" in html
