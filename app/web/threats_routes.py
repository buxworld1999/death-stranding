"""Vistas Web Jinja2 para el registro táctico de BTs y enemigos."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from app.services import equipment_service, threat_service
from app.utils.responses import paginate_items
from app.utils.validators import parse_enum_param, parse_pagination

threats_web_bp = Blueprint("threats_web", __name__, url_prefix="/threats")


@threats_web_bp.get("")
def list_view() -> str:
    """Listado filtrable de Entes Varados (BTs), MULEs y Homo Demens."""
    page, limit = parse_pagination(request.args)
    category = parse_enum_param(
        request.args,
        "category",
        threat_service.VALID_THREAT_CATEGORIES,
    )
    danger_level = parse_enum_param(
        request.args,
        "danger_level",
        threat_service.VALID_DANGER_LEVELS,
    )
    region = parse_enum_param(request.args, "region", threat_service.VALID_REGIONS)
    search = request.args.get("search", "").strip()

    all_items = threat_service.list_threats(
        category=category,
        danger_level=danger_level,
        region=region,
        search=search or None,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)

    return render_template(
        "threats/list.html",
        threats=items,
        meta=meta,
        filters={
            "category": category or "",
            "danger_level": danger_level or "",
            "region": region or "",
            "search": search,
        },
    )


@threats_web_bp.get("/<string:threat_id>")
def detail_view(threat_id: str) -> str:
    """Análisis táctico de amenaza con equipamiento efectivo enlazado."""
    threat = threat_service.get_threat_by_id(threat_id)
    equipment_map = {eq["id"]: eq for eq in equipment_service.list_equipment()}
    effective_equipment = [
        equipment_map[eq_id]
        for eq_id in threat["effective_equipment_ids"]
        if eq_id in equipment_map
    ]

    return render_template(
        "threats/detail.html",
        threat=threat,
        effective_equipment=effective_equipment,
    )
