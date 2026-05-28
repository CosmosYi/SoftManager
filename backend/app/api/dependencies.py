"""权限校验依赖。"""
from __future__ import annotations

from functools import wraps
from typing import Callable

from fastapi import Header, HTTPException

from app.modules.auth.service import AuthService
from app.modules.reservation.service import ReservationError


def require_permission(*required_permissions: str):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            auth_service: AuthService | None = kwargs.get("auth_service")
            token: str | None = kwargs.get("token")

            if not auth_service or not token:
                raise HTTPException(status_code=401, detail="未登录或登录已过期")

            try:
                user = auth_service.get_current_user(token)
                permissions = auth_service.get_permissions(user.id)
                for perm in required_permissions:
                    if perm not in permissions:
                        raise HTTPException(status_code=403, detail=f"无权限访问: 需要 {perm}")
                kwargs["current_user"] = user
            except ReservationError as exc:
                raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

            return await func(*args, **kwargs)

        return wrapper

    return decorator


async def get_current_user_from_token(
    auth_service: AuthService,
    authorization: str | None = Header(None),
) -> object:
    if not authorization:
        raise HTTPException(status_code=401, detail="未提供认证令牌")

    token = authorization[7:] if authorization.startswith("Bearer ") else authorization

    try:
        return auth_service.get_current_user(token)
    except ReservationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


def check_permissions(user_id: int, auth_service: AuthService, *required_permissions: str) -> None:
    permissions = auth_service.get_permissions(user_id)
    for perm in required_permissions:
        if perm not in permissions:
            raise HTTPException(status_code=403, detail=f"无权限: 需要 {perm}")


__all__ = ["require_permission", "get_current_user_from_token", "check_permissions"]
