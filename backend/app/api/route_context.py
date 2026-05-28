from __future__ import annotations

from dataclasses import dataclass

from app.core.container import ServiceContainer
from app.modules.reservation.service import ReservationError


@dataclass(frozen=True)
class RouteContext:
    repo: object
    clock: object
    reservation_service: object
    auth_service: object
    admin_service: object
    sign_service: object
    notification_service: object
    audit_log_service: object
    rbac_service: object
    assistant_service: object
    agent_service: object

    @classmethod
    def from_container(cls, container: ServiceContainer) -> "RouteContext":
        return cls(
            repo=container.repo,
            clock=container.clock,
            reservation_service=container.reservation_service,
            auth_service=container.auth_service,
            admin_service=container.admin_service,
            sign_service=container.sign_service,
            notification_service=container.notification_service,
            audit_log_service=container.audit_log_service,
            rbac_service=container.rbac_service,
            assistant_service=container.assistant_service,
            agent_service=container.agent_service,
        )

    def bearer_token(self, authorization: str | None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise ReservationError("未登录或登录已过期", 401)
        return authorization.removeprefix("Bearer ").strip()

    def current_user(self, authorization: str | None):
        return self.auth_service.get_current_user(self.bearer_token(authorization))

    def require_permission(self, authorization: str | None, permission: str):
        user = self.current_user(authorization)
        permissions = self.auth_service.get_permissions(user.id)
        if permission not in permissions:
            raise ReservationError("无权限访问该接口", 403)
        return user

    def record_audit(self, actor_id: int, action: str, target_type: str, target_id: int, detail: str) -> None:
        self.audit_log_service.record(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
