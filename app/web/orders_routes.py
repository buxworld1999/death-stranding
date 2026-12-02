"""Vistas Web Jinja2 para la terminal Bridges de pedidos, entregas y Likes."""

from __future__ import annotations

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from app.services import character_service, facility_service, order_service
from app.utils.exceptions import ApiError
from app.utils.responses import paginate_items
from app.utils.validators import parse_bool_param, parse_enum_param, parse_pagination

orders_web_bp = Blueprint("orders_web", __name__, url_prefix="/orders")


@orders_web_bp.get("")
def list_view() -> str:
    """Terminal de pedidos con filtros combinados y ordenamiento."""
    page, limit = parse_pagination(request.args)
    order_type = parse_enum_param(request.args, "type", order_service.VALID_ORDER_TYPES)
    status = parse_enum_param(request.args, "status", order_service.VALID_ORDER_STATUSES)
    region = parse_enum_param(request.args, "region", order_service.VALID_REGIONS)
    fragility = parse_enum_param(
        request.args,
        "fragility",
        order_service.VALID_FRAGILITIES,
    )
    rank = parse_enum_param(request.args, "rank", order_service.VALID_RANKS)
    bt_zone = parse_bool_param(request.args, "bt_zone")
    sort_by = (
        parse_enum_param(
            request.args,
            "sort_by",
            order_service.VALID_SORT_FIELDS,
            default="created_at",
        )
        or "created_at"
    )
    sort_order = (
        parse_enum_param(
            request.args,
            "order",
            order_service.VALID_SORT_DIRECTIONS,
            default="desc",
        )
        or "desc"
    )

    all_items = order_service.list_orders(
        order_type=order_type,
        status=status,
        region=region,
        fragility=fragility,
        rank=rank,
        bt_zone=bt_zone,
        sort_by=sort_by,
        order=sort_order,
    )
    items, meta = paginate_items(all_items, page=page, limit=limit)
    facilities_map = {f["id"]: f for f in facility_service.list_facilities()}

    return render_template(
        "orders/list.html",
        orders=items,
        meta=meta,
        facilities_map=facilities_map,
        filters={
            "type": order_type or "",
            "status": status or "",
            "region": region or "",
            "fragility": fragility or "",
            "rank": rank or "",
            "bt_zone": "" if bt_zone is None else str(bt_zone).lower(),
            "sort_by": sort_by,
            "order": sort_order,
        },
    )


@orders_web_bp.route("/new", methods=["GET", "POST"])
def create_view() -> str | Response:
    """Formulario para crear un nuevo pedido en la terminal Bridges."""
    facilities = facility_service.list_facilities()
    characters = character_service.list_characters()

    if request.method == "POST":
        try:
            weight_kg = float(request.form.get("cargo_weight_kg", "0"))
            units = int(request.form.get("cargo_units", "1"))
        except ValueError:
            flash("Peso y cantidad de cajas deben tener valores numéricos válidos.", "error")
            return render_template(
                "orders/create.html",
                facilities=facilities,
                characters=characters,
                form_data=request.form,
            )

        payload = {
            "title": request.form.get("title", ""),
            "description": request.form.get("description", ""),
            "type": request.form.get("type", "standard"),
            "cargo_weight_kg": weight_kg,
            "cargo_units": units,
            "fragility": request.form.get("fragility", "medium"),
            "origin_facility_id": request.form.get("origin_facility_id", ""),
            "destination_facility_id": request.form.get("destination_facility_id", ""),
            "region": request.form.get("region", "central"),
            "requester_character_id": request.form.get("requester_character_id") or None,
            "porter_character_id": request.form.get("porter_character_id") or None,
            "route_hazards": {
                "timefall_risk": request.form.get("timefall_risk", "medium"),
                "bt_zone": request.form.get("bt_zone") == "on",
                "mule_or_terrorist_zone": request.form.get("mule_or_terrorist_zone") == "on",
            },
        }
        try:
            created = order_service.create_order(payload)
            flash(
                f"Pedido {created['order_code']} registrado exitosamente en la terminal Bridges.",
                "success",
            )
            return redirect(url_for("orders_web.detail_view", order_id=created["id"]))
        except ApiError as err:
            flash(err.message, "error")
            return render_template(
                "orders/create.html",
                facilities=facilities,
                characters=characters,
                form_data=request.form,
            )

    return render_template(
        "orders/create.html",
        facilities=facilities,
        characters=characters,
        form_data={},
    )


@orders_web_bp.get("/<string:order_id>")
def detail_view(order_id: str) -> str:
    """Detalle completo de un pedido con controles de entrega, Likes y cancelación."""
    order = order_service.get_order_by_id(order_id)
    origin = facility_service.get_facility_by_id(order["origin_facility_id"])
    destination = facility_service.get_facility_by_id(order["destination_facility_id"])
    characters = character_service.list_characters()
    characters_map = {c["id"]: c for c in characters}
    requester = (
        characters_map.get(order["requester_character_id"])
        if order["requester_character_id"]
        else None
    )
    porter = (
        characters_map.get(order["porter_character_id"])
        if order["porter_character_id"]
        else None
    )

    return render_template(
        "orders/detail.html",
        order=order,
        origin=origin,
        destination=destination,
        requester=requester,
        porter=porter,
        characters=characters,
    )


@orders_web_bp.post("/<string:order_id>/update")
def update_action(order_id: str) -> Response:
    """Actualiza el estado, daño o portador del pedido desde la vista detalle."""
    raw_damage = request.form.get("damage_percent", "0").strip()
    try:
        damage_val = float(raw_damage)
    except ValueError:
        flash("El porcentaje de daño debe ser numérico.", "error")
        return redirect(url_for("orders_web.detail_view", order_id=order_id))

    payload = {
        "status": request.form.get("status", "pending"),
        "damage_percent": damage_val,
        "porter_character_id": request.form.get("porter_character_id") or None,
    }
    try:
        updated = order_service.update_order(order_id, payload)
        rank_msg = f" | Calificación obtenida: {updated['rank']}" if updated["rank"] else ""
        flash(
            f"Pedido {updated['order_code']} actualizado a '{updated['status']}'{rank_msg}.",
            "success",
        )
    except ApiError as err:
        flash(err.message, "error")

    return redirect(url_for("orders_web.detail_view", order_id=order_id))


@orders_web_bp.post("/<string:order_id>/like")
def like_action(order_id: str) -> Response:
    """Envía Likes del Social Strand System desde la interfaz web."""
    raw_amount = request.form.get("amount", "25").strip()
    try:
        amount = int(raw_amount)
    except ValueError:
        flash("La cantidad de Likes debe ser un número entero.", "error")
        return redirect(url_for("orders_web.detail_view", order_id=order_id))

    try:
        result = order_service.send_likes_to_order(order_id, {"amount": amount})
        flash(
            f"+{result['likes_added']} Likes enviados al pedido {result['order_code']} (Total: {result['total_likes']}).",
            "success",
        )
    except ApiError as err:
        flash(err.message, "error")

    return redirect(url_for("orders_web.detail_view", order_id=order_id))


@orders_web_bp.post("/<string:order_id>/delete")
def delete_action(order_id: str) -> Response:
    """Cancela y elimina un pedido redirigiendo al listado de la terminal."""
    try:
        removed = order_service.delete_order(order_id)
        flash(removed["message"], "success")
    except ApiError as err:
        flash(err.message, "error")
        return redirect(url_for("orders_web.detail_view", order_id=order_id))

    return redirect(url_for("orders_web.list_view"))
