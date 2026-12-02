"""Pruebas exhaustivas de los 22 endpoints REST v1 y sus reglas de negocio."""

from __future__ import annotations

from flask.testing import FlaskClient


def test_endpoint_01_get_game(client: FlaskClient) -> None:
    res = client.get("/api/v1/game")
    assert res.status_code == 200
    body = res.get_json()
    assert body["success"] is True
    assert body["data"]["id"] == "ds-2019-dc"
    assert body["data"]["directors_cut_title"] == "Death Stranding Director's Cut"


def test_endpoint_02_and_03_episodes(client: FlaskClient) -> None:
    res = client.get("/api/v1/episodes?has_boss=true")
    assert res.status_code == 200
    body = res.get_json()
    assert body["success"] is True
    assert body["meta"]["total_items"] == 2
    assert all(ep["has_boss"] is True for ep in body["data"])

    detail = client.get("/api/v1/episodes/ep-00")
    assert detail.status_code == 200
    assert detail.get_json()["data"]["title"] == "Prólogo: Porter"

    missing = client.get("/api/v1/episodes/ep-99")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "EPISODE_NOT_FOUND"


def test_endpoint_04_05_06_characters_and_orders(client: FlaskClient) -> None:
    res = client.get("/api/v1/characters?has_dooms=true&limit=2&page=1")
    assert res.status_code == 200
    body = res.get_json()
    assert len(body["data"]) == 2
    assert body["meta"]["total_items"] == 4
    assert body["meta"]["total_pages"] == 2

    detail = client.get("/api/v1/characters/char-higgs")
    assert detail.status_code == 200
    assert detail.get_json()["data"]["faction"] == "Homo Demens"

    orders_res = client.get("/api/v1/characters/char-deadman/orders")
    assert orders_res.status_code == 200
    orders_body = orders_res.get_json()
    assert orders_body["meta"]["total_items"] == 1
    assert orders_body["data"][0]["id"] == "ord-001"

    assert client.get("/api/v1/characters/char-unknown/orders").status_code == 404


def test_endpoint_07_to_10_facilities_and_connection(client: FlaskClient) -> None:
    res = client.get("/api/v1/facilities?region=central")
    assert res.status_code == 200
    assert res.get_json()["meta"]["total_items"] == 2

    detail = client.get("/api/v1/facilities/fac-capital-knot")
    assert detail.status_code == 200
    assert detail.get_json()["data"]["connection_level"] == 5.0

    fac_orders = client.get("/api/v1/facilities/fac-port-knot/orders?direction=destination")
    assert fac_orders.status_code == 200
    assert fac_orders.get_json()["meta"]["total_items"] == 2

    # Regla 5.4: connection_level >= 1.0 activa automáticamente chiral_network_connected
    patch_ok = client.patch(
        "/api/v1/facilities/fac-craftsman/connection",
        json={"connection_level": 2.5},
    )
    assert patch_ok.status_code == 200
    patched_data = patch_ok.get_json()["data"]
    assert patched_data["connection_level"] == 2.5
    assert patched_data["chiral_network_connected"] is True

    patch_invalid = client.patch(
        "/api/v1/facilities/fac-craftsman/connection",
        json={"connection_level": 6.0},
    )
    assert patch_invalid.status_code == 422
    assert patch_invalid.get_json()["error"]["code"] == "INVALID_CONNECTION_LEVEL"


def test_endpoint_11_to_16_orders_crud_and_likes(client: FlaskClient) -> None:
    # 11: Listado filtrado
    list_res = client.get("/api/v1/orders?status=pending&region=eastern")
    assert list_res.status_code == 200
    assert list_res.get_json()["meta"]["total_items"] == 1

    # 12: Detalle
    get_res = client.get("/api/v1/orders/ord-002")
    assert get_res.status_code == 200
    assert get_res.get_json()["data"]["status"] == "in_transit"

    # 13: Crear pedido válido e inválido (misma ruta origen/destino -> 422)
    bad_route = client.post(
        "/api/v1/orders",
        json={
            "title": "Ruta inválida",
            "description": "Mismo nodo",
            "type": "standard",
            "cargo_weight_kg": 20.0,
            "cargo_units": 1,
            "fragility": "low",
            "origin_facility_id": "fac-lake-knot",
            "destination_facility_id": "fac-lake-knot",
            "region": "central",
            "route_hazards": {
                "timefall_risk": "low",
                "bt_zone": False,
                "mule_or_terrorist_zone": False,
            },
        },
    )
    assert bad_route.status_code == 422
    assert bad_route.get_json()["error"]["code"] == "INVALID_ROUTE"

    created_res = client.post(
        "/api/v1/orders",
        json={
            "title": "Placas de titanio para estación de Lake Knot",
            "description": "Entrega estándar de refuerzos estructurales.",
            "type": "urgent",
            "cargo_weight_kg": 84.5,
            "cargo_units": 4,
            "fragility": "low",
            "origin_facility_id": "fac-craftsman",
            "destination_facility_id": "fac-lake-knot",
            "region": "central",
            "requester_character_id": "char-die-hardman",
            "porter_character_id": "char-sam",
            "route_hazards": {
                "timefall_risk": "medium",
                "bt_zone": False,
                "mule_or_terrorist_zone": True,
            },
        },
    )
    assert created_res.status_code == 201
    created_order = created_res.get_json()["data"]
    assert created_order["id"] == "ord-005"
    assert created_order["order_code"] == "ORD-005"
    assert created_order["status"] == "pending"

    # 15: Likes en pedido no entregado -> 422
    like_pending = client.post("/api/v1/orders/ord-005/like", json={"amount": 10})
    assert like_pending.status_code == 422
    assert like_pending.get_json()["error"]["code"] == "ORDER_NOT_DELIVERED"

    # 14: Entregar ord-005 (urgent + 0% daño -> LoL) y ord-002 (standard + 4% daño -> S)
    deliver_lol = client.patch(
        "/api/v1/orders/ord-005",
        json={"status": "delivered", "damage_percent": 0},
    )
    assert deliver_lol.status_code == 200
    assert deliver_lol.get_json()["data"]["rank"] == "LoL"
    assert deliver_lol.get_json()["data"]["delivered_at"] is not None

    deliver_s = client.patch(
        "/api/v1/orders/ord-002",
        json={"status": "delivered", "damage_percent": 4},
    )
    assert deliver_s.status_code == 200
    assert deliver_s.get_json()["data"]["rank"] == "S"

    # 15: Likes válidos en ord-001 (420 + 25 = 445)
    like_ok = client.post("/api/v1/orders/ord-001/like", json={"amount": 25})
    assert like_ok.status_code == 200
    assert like_ok.get_json()["data"]["total_likes"] == 445

    # 16: Cancelar / eliminar ord-003
    del_res = client.delete("/api/v1/orders/ord-003")
    assert del_res.status_code == 200
    assert del_res.get_json()["data"]["deleted"] is True
    assert client.get("/api/v1/orders/ord-003").status_code == 404


def test_endpoint_17_to_22_equipment_threats_and_stats(client: FlaskClient) -> None:
    # 17 & 18: Equipamiento
    eq_list = client.get("/api/v1/equipment?is_directors_cut=true")
    assert eq_list.status_code == 200
    assert eq_list.get_json()["meta"]["total_items"] == 2

    eq_detail = client.get("/api/v1/equipment/eq-power-skeleton")
    assert eq_detail.status_code == 200
    assert eq_detail.get_json()["data"]["category"] == "exoskeleton"

    # 19: Crear equipamiento y validar regla de vehículo sin capacidad -> 422
    bad_vehicle = client.post(
        "/api/v1/equipment",
        json={
            "name": "Camión experimental",
            "category": "vehicle",
            "level": 1,
            "weight_kg": None,
            "cargo_capacity_kg": None,
            "battery_or_ammo": "Batería quiral",
            "unlock_facility_id": "fac-lake-knot",
            "unlock_connection_level": 2.0,
            "is_directors_cut": False,
            "description": "Vehículo de prueba.",
        },
    )
    assert bad_vehicle.status_code == 422

    new_eq = client.post(
        "/api/v1/equipment",
        json={
            "name": "Catapulta de carga",
            "category": "tool",
            "level": 1,
            "weight_kg": 8.0,
            "cargo_capacity_kg": 120.0,
            "battery_or_ammo": "1 unidad PCC Nv. 2 por despliegue",
            "unlock_facility_id": "fac-lake-knot",
            "unlock_connection_level": 3.0,
            "is_directors_cut": True,
            "description": "Estructura quiral portátil para lanzar contenedores.",
        },
    )
    assert new_eq.status_code == 201
    assert new_eq.get_json()["data"]["id"] == "eq-catapulta-de-carga"

    # 20 & 21: Amenazas
    th_list = client.get("/api/v1/threats?danger_level=high")
    assert th_list.status_code == 200
    assert th_list.get_json()["meta"]["total_items"] == 2

    th_detail = client.get("/api/v1/threats/thr-bt-gazer")
    assert th_detail.status_code == 200
    assert th_detail.get_json()["data"]["chiral_crystal_reward"] == 45

    # 22: Estadísticas UCA dinámicas (reflejando el nuevo equipo creado: 7 ítems)
    stats_res = client.get("/api/v1/stats/uca")
    assert stats_res.status_code == 200
    stats = stats_res.get_json()["data"]
    assert stats["chiral_network"]["coverage_percent"] == 66.67
    assert stats["orders_summary"]["total_likes"] == 605
    assert stats["catalog_counts"]["equipment_and_vehicles"] == 7


def test_api_error_handling_bad_params_and_unknown_routes(client: FlaskClient) -> None:
    bad_page = client.get("/api/v1/characters?page=0")
    assert bad_page.status_code == 400
    assert bad_page.get_json()["success"] is False

    unknown_api = client.get("/api/v1/ruta-inexistente")
    assert unknown_api.status_code == 404
    assert unknown_api.get_json()["error"]["code"] == "ENDPOINT_NOT_FOUND"
