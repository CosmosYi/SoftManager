from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.route_context import RouteContext
from app.api.schemas import ApiResponse, UpdateParameterRequest


def register_admin_system_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/admin/parameters", response_model=ApiResponse)
    def admin_parameters(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "system:param")
        return ApiResponse(data=context.admin_service.list_system_parameters())

    @app.put("/api/admin/parameters/{key}", response_model=ApiResponse)
    def admin_update_parameter(
        key: str,
        payload: UpdateParameterRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "system:param")
        updated = context.admin_service.update_system_parameter(key, payload.value)
        context.record_audit(actor.id, "SYSTEM_PARAMETER_UPDATED", "system_parameter", 0, f"{key}={payload.value}")
        return ApiResponse(message="更新成功", data=updated)

    @app.get("/api/admin/audit-logs", response_model=ApiResponse)
    def admin_audit_logs(
        actor_id: int | None = None,
        action: str | None = None,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:view")
        logs = context.audit_log_service.list_logs(actor_id=actor_id, action=action)
        return ApiResponse(data=[context.audit_log_item(item) for item in logs])
