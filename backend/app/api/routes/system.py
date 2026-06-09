from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.schemas import ApiResponse
from app.api.route_context import RouteContext


def register_system_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/system/time", response_model=ApiResponse)
    def system_time() -> ApiResponse:
        return ApiResponse(
            data={
                "currentTime": context.clock.aware_now().isoformat(),
                "timezone": context.clock.timezone_name,
            }
        )

    @app.get("/api/stats/dashboard", response_model=ApiResponse)
    def stats_dashboard(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.current_user(authorization)
        return ApiResponse(data=context.system_service.dashboard_stats())
