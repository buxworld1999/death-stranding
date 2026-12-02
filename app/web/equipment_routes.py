"""Vistas Web Jinja2 para el catálogo y fabricación de equipamiento y vehículos."""

from __future__ import annotations

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from app.services import equipment_service, facility_service, threat_service
from app.utils.exceptions import ApiError
from app.utils.responses import paginate_items
from app.utils.validators import (
    parse_bool_param,
    parse_enum_param,
    parse_int_param,
    parse_pagination,
)

equipment_web_bp = Blueprint("equipment_web", __name__, url_prefix="/equipment")


@equipment_web_bp.get("")
def list_view() -> str:
    """Catálogo filtrable de equipamiento, herramientas, armas y vehículos."""
    page, limit = parse_pagination(request.args)
    category = parse_enum_param(
        request.args,
        "category",
        equipment_service.VALID_EQUIPMENT_CATEGORIES,
    )
    level = parse_int_param(request.args, "level", allowed=equipment_service.VALID_LEVELS)
    is_directors_cut = parse_bool_param(request.args, "is_directors_cut")
    search = request.args.get("search", "").strip()

    all_items = equipment_service.list_equipment(
        category=category,
        level=level,
        is_directors_cut=is_directors_cut,
        search=search or None,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}

    return render_template(
        "equipment/list.html",
        equipment_list=items,
        meta=meta,
        facilities_map=facilities_map,
        filters={
            "category": category or "",
            "level": "" if level is None else str(level),
            "is_directors_cut": "" if is_directors_cut is None else str(is_directors_cut).lower(),
            "search": search,
        },
    )


@equipment_web_bp.route("/new", methods=["GET", "POST"])
def create_view() -> str | Response:
    """Formulario para registrar un nuevo plano de equipo o vehículo."""
    facilities = facility_service.list_facilities()

    if request.method == "POST":
        raw_weight = request.form.get("weight_kg", "").strip()
        raw_capacity = request.form.get("cargo_capacity_kg", "").strip()
        try:
            level_val = int(request.form.get("level", "1"))
            unlock_lvl = float(request.form.get("unlock_connection_level", "1.0"))
            weight_val = float(raw_weight) if raw_weight else None
            capacity_val = float(raw_capacity) if raw_capacity else None
        except ValueError:
            flash("Verifique los campos numéricos (nivel, peso, capacidad y estrellas).", "error")
            return render_template(
                "equipment/create.html",
                facilities=facilities,
                form_data=request.form,
            )

        payload = {
            "name": request.form.get("name", ""),
            "category": request.form.get("category", "tool"),
            "level": level_val,
            "weight_kg": weight_val,
            "cargo_capacity_kg": capacity_val,
            "battery_or_ammo": request.form.get("battery_or_ammo", ""),
            "unlock_facility_id": request.form.get("unlock_facility_id", ""),
            "unlock_connection_level": unlock_lvl,
            "is_directors_cut": request.form.get("is_directors_cut") == "on",
            "description": request.form.get("description", ""),
        }
        try:
            created = equipment_service.create_equipment(payload)
            flash(f"Plano '{created['name']}' registrado en el catálogo Bridges.", "success")
            return redirect(url_for("equipment_web.detail_view", equipment_id=created["id"]))
        except ApiError as err:
            flash(err.message, "error")
            return render_template(
                "equipment/create.html",
                facilities=facilities,
                form_data=request.form,
            )

    return render_template(
        "equipment/create.html",
        facilities=facilities,
        form_data={},
    )


@equipment_web_bp.get("/<string:equipment_id>")
def detail_view(equipment_id: str) -> str:
    """Ficha técnica de equipo/vehículo y amenazas contra las que resulta efectivo."""
    item = equipment_service.get_equipment_by_id(equipment_id)
    unlock_facility = facility_service.get_facility_by_id(item["unlock_facility_id"])
    effective_against = [
        t
        for t in threat_service.list_threats()
        if item["id"] in t["effective_equipment_ids"]
    ]

    return render_template(
        "equipment/detail.html",
        item=item,
        unlock_facility=unlock_facility,
        effective_against=effective_against,
    )
