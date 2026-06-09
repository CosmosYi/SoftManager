from __future__ import annotations

from fastapi import FastAPI

from app.api.route_context import RouteContext
from app.api.routes.admin_rbac import register_admin_rbac_routes
from app.api.routes.admin_reservations import register_admin_reservation_routes
from app.api.routes.admin_rooms import register_admin_room_routes
from app.api.routes.admin_seats import register_admin_seat_routes
from app.api.routes.admin_system import register_admin_system_routes


def register_admin_routes(app: FastAPI, context: RouteContext) -> None:
    register_admin_room_routes(app, context)
    register_admin_seat_routes(app, context)
    register_admin_reservation_routes(app, context)
    register_admin_system_routes(app, context)
    register_admin_rbac_routes(app, context)
