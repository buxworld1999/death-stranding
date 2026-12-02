"""Vistas Web del panel principal UCA, episodios y explorador de endpoints."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from app.services import character_service, facility_service, game_service, order_service, stats_service
from app.utils.responses import paginate_items
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

dashboard_web_bp = Blueprint("dashboard_web", __name__)

API_ENDPOINTS_CATALOG = [
    {"num": 1, "module": "Juego", "method": "GET", "path": "/api/v1/game", "desc": "Ficha técnica de Death Stranding y Director's Cut", "sample_url": "/api/v1/game"},
    {"num": 2, "module": "Episodios", "method": "GET", "path": "/api/v1/episodes", "desc": "Listar episodios con filtros y paginación", "sample_url": "/api/v1/episodes"},
    {"num": 3, "module": "Episodios", "method": "GET", "path": "/api/v1/episodes/{id}", "desc": "Detalle de un episodio específico", "sample_url": "/api/v1/episodes/ep-00"},
    {"num": 4, "module": "Personajes", "method": "GET", "path": "/api/v1/characters", "desc": "Listar personajes con filtros (DOOMS, facción, repatriado)", "sample_url": "/api/v1/characters"},
    {"num": 5, "module": "Personajes", "method": "GET", "path": "/api/v1/characters/{id}", "desc": "Ficha completa de un personaje", "sample_url": "/api/v1/characters/char-sam"},
    {"num": 6, "module": "Personajes", "method": "GET", "path": "/api/v1/characters/{id}/orders", "desc": "Pedidos asociados a un personaje", "sample_url": "/api/v1/characters/char-sam/orders"},
    {"num": 7, "module": "Instalaciones", "method": "GET", "path": "/api/v1/facilities", "desc": "Listar Ciudades Knot, Centros y Preppers", "sample_url": "/api/v1/facilities"},
    {"num": 8, "module": "Instalaciones", "method": "GET", "path": "/api/v1/facilities/{id}", "desc": "Detalle de una instalación", "sample_url": "/api/v1/facilities/fac-capital-knot"},
    {"num": 9, "module": "Instalaciones", "method": "GET", "path": "/api/v1/facilities/{id}/orders", "desc": "Pedidos de origen o destino de una instalación", "sample_url": "/api/v1/facilities/fac-port-knot/orders"},
    {"num": 10, "module": "Instalaciones", "method": "PATCH", "path": "/api/v1/facilities/{id}/connection", "desc": "Actualizar nivel de estrellas y conexión a la Red Quiral", "sample_url": None},
    {"num": 11, "module": "Pedidos", "method": "GET", "path": "/api/v1/orders", "desc": "Listar pedidos con filtros combinados y ordenamiento", "sample_url": "/api/v1/orders"},
    {"num": 12, "module": "Pedidos", "method": "GET", "path": "/api/v1/orders/{id}", "desc": "Detalle completo de un pedido", "sample_url": "/api/v1/orders/ord-001"},
    {"num": 13, "module": "Pedidos", "method": "POST", "path": "/api/v1/orders", "desc": "Crear nuevo pedido en la terminal Bridges", "sample_url": None},
    {"num": 14, "module": "Pedidos", "method": "PATCH", "path": "/api/v1/orders/{id}", "desc": "Actualizar estado, daño y calcular calificación automática", "sample_url": None},
    {"num": 15, "module": "Pedidos", "method": "POST", "path": "/api/v1/orders/{id}/like", "desc": "Enviar Likes (Social Strand System) a un pedido entregado", "sample_url": None},
    {"num": 16, "module": "Pedidos", "method": "DELETE", "path": "/api/v1/orders/{id}", "desc": "Cancelar y eliminar un pedido", "sample_url": None},
    {"num": 17, "module": "Equipamiento", "method": "GET", "path": "/api/v1/equipment", "desc": "Listar equipamiento, armas y vehículos", "sample_url": "/api/v1/equipment"},
    {"num": 18, "module": "Equipamiento", "method": "GET", "path": "/api/v1/equipment/{id}", "desc": "Detalle técnico de equipo o vehículo", "sample_url": "/api/v1/equipment/eq-power-skeleton"},
    {"num": 19, "module": "Equipamiento", "method": "POST", "path": "/api/v1/equipment", "desc": "Registrar nuevo equipo o vehículo en el catálogo", "sample_url": None},
    {"num": 20, "module": "Amenazas", "method": "GET", "path": "/api/v1/threats", "desc": "Listar BTs y facciones enemigas", "sample_url": "/api/v1/threats"},
    {"num": 21, "module": "Amenazas", "method": "GET", "path": "/api/v1/threats/{id}", "desc": "Ficha táctica de un BT o enemigo", "sample_url": "/api/v1/threats/thr-bt-gazer"},
    {"num": 22, "module": "Estadísticas", "method": "GET", "path": "/api/v1/stats/uca", "desc": "Estadísticas dinámicas de la UCA y Red Quiral", "sample_url": "/api/v1/stats/uca"},
]


@dashboard_web_bp.get("/")
def index() -> str:
    """Panel central UCA con ficha del juego, cobertura regional y pedidos recientes."""
    game = game_service.get_game_info()
    stats = stats_service.get_uca_stats()
    episodes = game_service.list_episodes()[:4]
    recent_orders = order_service.list_orders(sort_by="created_at", order="desc")[:4]
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}

    return render_template(
        "dashboard/index.html",
        game=game,
        stats=stats,
        episodes=episodes,
        recent_orders=recent_orders,
        facilities_map=facilities_map,
    )


@dashboard_web_bp.get("/episodes")
def episodes() -> str:
    """Listado filtrable de episodios de la campaña."""
    page, limit = parse_pagination(request.args)
    region_focus = parse_enum_param(
        request.args,
        "region_focus",
        game_service.VALID_EPISODE_REGIONS,
    )
    has_boss = parse_bool_param(request.args, "has_boss")
    search = request.args.get("search", "").strip()

    all_items = game_service.list_episodes(
        region_focus=region_focus,
        has_boss=has_boss,
        search=search or None,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)
    characters_map = {c["id"]: c for c in character_service.list_characters()}

    return render_template(
        "dashboard/episodes.html",
        episodes=items,
        meta=meta,
        characters_map=characters_map,
        filters={
            "region_focus": region_focus or "",
            "has_boss": "" if has_boss is None else str(has_boss).lower(),
            "search": search,
        },
    )


@dashboard_web_bp.get("/episodes/<string:episode_id>")
def episode_detail(episode_id: str) -> str:
    """Detalle de episodio con personajes protagonistas enlazados."""
    episode = game_service.get_episode_by_id(episode_id)
    characters_map = {c["id"]: c for c in character_service.list_characters()}
    featured_characters = [
        characters_map[cid]
        for cid in episode["featured_character_ids"]
        if cid in characters_map
    ]
    return render_template(
        "dashboard/episode_detail.html",
        episode=episode,
        featured_characters=featured_characters,
    )


@dashboard_web_bp.get("/api-explorer")
def api_explorer() -> str:
    """Catálogo interactivo de los 22 endpoints REST JSON."""
    return render_template(
        "dashboard/api_explorer.html",
        endpoints=API_ENDPOINTS_CATALOG,
    )
