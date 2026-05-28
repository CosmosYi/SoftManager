from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.schemas import ApiResponse, CurrentUserItem, LoginRequest
from app.api.route_context import RouteContext


def register_auth_routes(app: FastAPI, context: RouteContext) -> None:
    @app.post(
        "/api/auth/login",
        response_model=ApiResponse,
        tags=["认证"],
        summary="用户登录",
        description="使用用户名和密码登录，返回 access token 和用户信息",
    )
    def login(payload: LoginRequest) -> ApiResponse:
        token, user = context.auth_service.login(payload.username, payload.password)
        permissions = context.auth_service.get_permissions(user.id)
        return ApiResponse(
            data={
                "accessToken": token,
                "user": CurrentUserItem(
                    id=user.id,
                    username=user.username,
                    realName=user.real_name or user.username,
                    roles=list(user.roles),
                    permissions=permissions,
                    creditScore=user.credit_score,
                ).model_dump(),
            }
        )

    @app.get(
        "/api/auth/me",
        response_model=ApiResponse,
        tags=["认证"],
        summary="获取当前用户信息",
        description="根据 Authorization header 中的 token 获取当前登录用户的详细信息",
    )
    def me(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        user = context.current_user(authorization)
        permissions = context.auth_service.get_permissions(user.id)
        return ApiResponse(
            data=CurrentUserItem(
                id=user.id,
                username=user.username,
                realName=user.real_name or user.username,
                roles=list(user.roles),
                permissions=permissions,
                creditScore=user.credit_score,
            ).model_dump()
        )
