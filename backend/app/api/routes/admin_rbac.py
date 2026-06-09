from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.route_context import RouteContext
from app.api.schemas import (
    ApiResponse,
    CreateUserRequest,
    UpdateRolePermissionsRequest,
    UpdateUserRequest,
    UpdateUserRolesRequest,
)


def register_admin_rbac_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/admin/rbac/roles", response_model=ApiResponse)
    def admin_rbac_roles(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "rbac:manage")
        return ApiResponse(data=context.rbac_service.list_roles())

    @app.put("/api/admin/rbac/roles/{role}/permissions", response_model=ApiResponse)
    def admin_update_role_permissions(
        role: str,
        payload: UpdateRolePermissionsRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = context.rbac_service.update_role_permissions(role, payload.permissions)
        context.record_audit(actor.id, "RBAC_ROLE_UPDATED", "role", 0, f"角色 {role} 权限更新")
        return ApiResponse(data=updated)

    @app.put("/api/admin/rbac/users/{user_id}/roles", response_model=ApiResponse)
    def admin_update_user_roles(
        user_id: int,
        payload: UpdateUserRolesRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = context.rbac_service.update_user_roles(user_id, payload.roles)
        context.record_audit(actor.id, "RBAC_USER_ROLES_UPDATED", "user", user_id, f"用户角色更新为 {','.join(payload.roles)}")
        return ApiResponse(data=updated)

    @app.get("/api/admin/users", response_model=ApiResponse)
    def admin_users(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "rbac:manage")
        return ApiResponse(data=[context.user_admin_item(item) for item in context.rbac_service.list_users()])

    @app.post("/api/admin/users", response_model=ApiResponse)
    def admin_create_user(
        payload: CreateUserRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        created = context.user_admin_item(
            context.rbac_service.create_user(
                username=payload.username,
                password=payload.password,
                department_id=payload.department_id,
                roles=payload.roles,
                real_name=payload.real_name,
                user_type=payload.user_type,
                status=payload.status,
            )
        )
        context.record_audit(actor.id, "USER_CREATED", "user", int(created["id"]), f"创建用户 {created['username']}")
        return ApiResponse(message="创建成功", data=created)

    @app.put("/api/admin/users/{user_id}", response_model=ApiResponse)
    def admin_update_user(
        user_id: int,
        payload: UpdateUserRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = context.user_admin_item(
            context.rbac_service.update_user(
                user_id=user_id,
                department_id=payload.department_id,
                status=payload.status,
                real_name=payload.real_name,
            )
        )
        context.record_audit(actor.id, "USER_UPDATED", "user", user_id, f"用户状态更新为 {payload.status}")
        return ApiResponse(data=updated)
