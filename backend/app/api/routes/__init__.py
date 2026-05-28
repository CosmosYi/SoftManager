from __future__ import annotations

from fastapi import FastAPI

from app.api.route_context import RouteContext
from app.api.routes.admin import register_admin_routes
from app.api.routes.assistant import register_assistant_routes
from app.api.routes.auth import register_auth_routes
from app.api.routes.reservation import register_reservation_routes
from app.api.routes.system import register_system_routes
from app.core.container import ServiceContainer


def register_api_routes(app: FastAPI, container: ServiceContainer) -> None:
    context = RouteContext.from_container(container)
    register_auth_routes(app, context)
    register_system_routes(app, context)
    register_reservation_routes(app, context)
    register_admin_routes(app, context)
    register_assistant_routes(app, context)


__all__ = ["register_api_routes"]
