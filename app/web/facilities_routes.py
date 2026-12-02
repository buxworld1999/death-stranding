"""Vistas Web Jinja2 para instalaciones y gestión de conexión a la Red Quiral."""

from __future__ import annotations

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from app.services import character_service, equipment_service, facility_service
from app.utils.exceptions import ApiError
from app.utils.responses import paginate_items
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

facilities_web_bp = Blueprint("facilities_web", __name__, url_prefix="/facilities")


@facilities_web_bp.get("")
def list_view() -> str:
    """Listado filtrable de Ciudades Knot, Centros de Distribución y Preppers."""
    page, limit = parse_pagination(request.args)
    region = parse_enum_param(request.args, "region", facility_service.VALID_REGIONS)
    facility_type = parse_enum_param(
        request.args,
        "type",
        facility_service.VALID_FACILITY_TYPES,
    )
    connected = parse_bool_param(request.args, "connected")
    search = request.args.get("search", "").strip()

    all_items = facility_service.list_facilities(
        region=region,
        facility_type=facility_type,
        connected=connected,
        search=search or None,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)

    return render_template(
        "facilities/list.html",
        facilities=items,
        meta=meta,
        filters={
            "region": region or "",
            "type": facility_type or "",
            "connected": "" if connected is None else str(connected).lower(),
            "search": search,
        },
    )


@facilities_web_bp.get("/<string:facility_id>")
def detail_view(facility_id: str) -> str:
    """Detalle de instalación, desbloqueos y formulario de conexión quiral."""
    facility = facility_service.get_facility_by_id(facility_id)
    contact_character = (
        character_service.get_character_by_id(facility["contact_character_id"])
        if facility["contact_character_id"]
        else None
    )
    facility_orders = facility_service.list_orders_for_facility(facility_id)
    unlocked_equipment = equipment_service.list_equipment(unlock_facility_id=facility_id)
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}

    return render_template(
        "facilities/detail.html",
        facility=facility,
        contact_character=contact_character,
        facility_orders=facility_orders,
        unlocked_equipment=unlocked_equipment,
        facilities_map=facilities_map,
    )


@facilities_web_bp.post("/<string:facility_id>/connection")
def update_connection(facility_id: str) -> Response:
    """Procesa el formulario web para actualizar nivel de estrellas y Red Quiral."""
    raw_level = request.form.get("connection_level", "").strip()
    connected_flag = request.form.get("chiral_network_connected") == "on"
    try:
        level_val = float(raw_level)
    except ValueError:
        flash("Ingrese un nivel numérico válido entre 0.0 y 5.0.", "error")
        return redirect(url_for("facilities_web.detail_view", facility_id=facility_id))

    try:
        updated = facility_service.update_facility_connection(
            facility_id,
            {
                "connection_level": level_val,
                "chiral_network_connected": connected_flag,
            },
        )
        estado = "CONECTADA" if updated["chiral_network_connected"] else "DESCONECTADA"
        flash(
            f"Red Quiral actualizada: {updated['name']} ({updated['connection_level']}★ — {estado}).",
            "success",
        )
    except ApiError as err:
        flash(err.message, "error")

    return redirect(url_for("facilities_web.detail_view", facility_id=facility_id))
