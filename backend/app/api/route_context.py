from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from app.api.presenters import (
    admin_room_item,
    admin_seat_item,
    audit_log_item,
    notification_item,
    opening_rule_item,
    reservation_item,
    seat_search_item,
    sign_code_item,
    user_admin_item,
    violation_item,
)
from app.core.clock import Clock
from app.core.container import ServiceContainer
from app.core.exceptions import AppError
from app.domain import (
    AuditLogRecord,
    NotificationRecord,
    OpeningRule,
    OpeningRuleSummary,
    Reservation,
    RoomSignCode,
    Seat,
    StudyRoom,
    User,
    ViolationRecord,
)
from app.domain.ports import PresenterRepository
from app.modules.admin.service import AdminService
from app.modules.assistant.service import AgentReservationService, AssistantService
from app.modules.audit.service import AuditLogService
from app.modules.auth.service import AuthService
from app.modules.notification.service import NotificationService
from app.modules.rbac.service import RbacService
from app.modules.reservation.service import ReservationService
from app.modules.signin.service import SignInService
from app.modules.system.service import SystemService


@dataclass(frozen=True)
class RouteContext:
    presenter_repo: PresenterRepository
    clock: Clock
    reservation_service: ReservationService
    auth_service: AuthService
    admin_service: AdminService
    sign_service: SignInService
    notification_service: NotificationService
    audit_log_service: AuditLogService
    rbac_service: RbacService
    assistant_service: AssistantService
    agent_service: AgentReservationService
    system_service: SystemService

    @classmethod
    def from_container(cls, container: ServiceContainer) -> "RouteContext":
        return cls(
            presenter_repo=container.repo,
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
            system_service=container.system_service,
        )

    def bearer_token(self, authorization: str | None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise AppError("未登录或登录已过期", 401)
        return authorization.removeprefix("Bearer ").strip()

    def current_user(self, authorization: str | None) -> User:
        return self.auth_service.get_current_user(self.bearer_token(authorization))

    def require_permission(self, authorization: str | None, permission: str) -> User:
        user = self.current_user(authorization)
        permissions = self.auth_service.get_permissions(user.id)
        if permission not in permissions:
            raise AppError("无权限访问该接口", 403)
        return user

    def record_audit(self, actor_id: int, action: str, target_type: str, target_id: int, detail: str) -> None:
        self.audit_log_service.record(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )

    def seat_search_item(self, seat: Seat) -> dict[str, object]:
        return seat_search_item(self.presenter_repo, seat)

    def reservation_item(self, reservation: Reservation) -> dict[str, object]:
        return reservation_item(self.presenter_repo, reservation)

    def notification_item(self, notification: NotificationRecord) -> dict[str, object]:
        return notification_item(notification)

    def admin_room_item(self, room: StudyRoom, opening_rule: OpeningRule | None = None) -> dict[str, object]:
        return admin_room_item(room, opening_rule)

    def admin_seat_item(self, seat: Seat) -> dict[str, object]:
        return admin_seat_item(seat)

    def opening_rule_item(self, item: OpeningRuleSummary) -> dict[str, object]:
        return opening_rule_item(item)

    def sign_code_item(self, sign_code: RoomSignCode) -> dict[str, object]:
        return sign_code_item(sign_code)

    def violation_item(self, violation: ViolationRecord) -> dict[str, object]:
        return violation_item(violation)

    def user_admin_item(self, item: Mapping[str, object]) -> dict[str, object]:
        return user_admin_item(item)

    def audit_log_item(self, item: Mapping[str, object] | AuditLogRecord) -> dict[str, object]:
        return audit_log_item(item)
