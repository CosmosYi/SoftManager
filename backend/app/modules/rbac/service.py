from __future__ import annotations

from loguru import logger

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.modules.reservation.service import ReservationError


class RbacService:
    def __init__(self, repo: InMemoryRepository, cache=None) -> None:
        self.repo = repo
        self.cache = cache

    def list_roles(self) -> list[dict[str, object]]:
        return [{"code": role, "permissions": permissions} for role, permissions in sorted(self.repo.list_roles().items())]

    def update_role_permissions(self, role: str, permissions: list[str]) -> dict[str, object]:
        updated_role, updated_permissions = self.repo.update_role_permissions(role, permissions)
        if self.cache:
            self.cache.delete_pattern("user:*:permissions")
            logger.info(f"清除权限缓存: role={role}")
        return {"code": updated_role, "permissions": updated_permissions}

    def update_user_roles(self, user_id: int, roles: list[str]) -> dict[str, object]:
        user = self.repo.update_user_roles(user_id, roles)
        if user is None:
            raise ReservationError("用户不存在", 404)
        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            self.cache.delete(CacheKeys.user_permissions(user_id))
            logger.info(f"清除用户权限缓存: user_id={user_id}")
        return {"userId": user.id, "username": user.username, "roles": list(user.roles)}

    def list_users(self) -> list[dict[str, object]]:
        return [
            {
                "id": user.id,
                "username": user.username,
                "realName": user.real_name or user.username,
                "departmentId": user.department_id,
                "roles": list(user.roles),
                "status": user.status,
                "userType": user.user_type,
                "creditScore": user.credit_score,
            }
            for user in self.repo.list_users()
        ]

    def create_user(
        self,
        username: str,
        password: str,
        department_id: int,
        roles: list[str],
        real_name: str,
        user_type: str,
        status: str,
    ) -> dict[str, object]:
        if not username.strip():
            raise ReservationError("用户名不能为空", 400)
        if len(password) < 6:
            raise ReservationError("初始密码长度不能少于 6 位", 400)
        if not roles:
            raise ReservationError("至少需要指定一个角色", 400)

        try:
            user = self.repo.create_user(
                username=username.strip(),
                password=password,
                department_id=department_id,
                roles=roles,
                real_name=real_name.strip(),
                user_type=user_type,
                status=status,
            )
        except ValueError as exc:
            if str(exc) == "username_exists":
                raise ReservationError("用户名已存在", 409) from exc
            raise

        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            self.cache.delete(CacheKeys.user_permissions(user.id))

        return {
            "id": user.id,
            "username": user.username,
            "realName": user.real_name or user.username,
            "departmentId": user.department_id,
            "roles": list(user.roles),
            "status": user.status,
            "userType": user.user_type,
        }

    def update_user(self, user_id: int, department_id: int, status: str, real_name: str) -> dict[str, object]:
        user = self.repo.update_user(user_id, department_id, status, real_name)
        if user is None:
            raise ReservationError("用户不存在", 404)
        return {
            "id": user.id,
            "username": user.username,
            "realName": user.real_name or user.username,
            "departmentId": user.department_id,
            "roles": list(user.roles),
            "status": user.status,
            "userType": user.user_type,
            "creditScore": user.credit_score,
        }


__all__ = ["RbacService"]
