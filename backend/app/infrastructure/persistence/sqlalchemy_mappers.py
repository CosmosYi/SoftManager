from __future__ import annotations

from app.domain import (
    AuditLogRecord,
    NotificationRecord,
    OpeningRule,
    Reservation,
    RoomSignCode,
    Seat,
    StudyRoom,
    User,
    ViolationRecord,
)
from app.infrastructure.persistence.sqlalchemy_models import (
    AuditLogModel,
    NotificationRecordModel,
    OpeningRuleModel,
    ReservationModel,
    RoomSignCodeModel,
    SeatModel,
    StudyRoomModel,
    UserModel,
    ViolationRecordModel,
)


def roles_to_text(roles: tuple[str, ...]) -> str:
    return ",".join(roles)


def text_to_roles(roles: str) -> tuple[str, ...]:
    return tuple(role for role in roles.split(",") if role)


def to_user(model: UserModel) -> User:
    return User(
        id=model.id,
        username=model.username,
        password=model.password,
        department_id=model.department_id,
        roles=text_to_roles(model.roles),
        real_name=model.real_name,
        user_type=model.user_type,
        status=model.status,
        credit_score=model.credit_score,
    )


def to_room(model: StudyRoomModel) -> StudyRoom:
    return StudyRoom(
        id=model.id,
        name=model.name,
        campus=model.campus,
        building=model.building,
        room_no=model.room_no,
        open_scope=model.open_scope,
        owner_department_id=model.owner_department_id,
        status=model.status,
    )


def to_seat(model: SeatModel) -> Seat:
    return Seat(
        id=model.id,
        room_id=model.room_id,
        seat_no=model.seat_no,
        near_power=model.near_power,
        near_window=model.near_window,
        status=model.status,
    )


def to_opening_rule(model: OpeningRuleModel) -> OpeningRule:
    return OpeningRule(
        room_id=model.room_id,
        open_start=model.open_start,
        open_end=model.open_end,
        status=model.status,
    )


def to_reservation(model: ReservationModel) -> Reservation:
    return Reservation(
        id=model.id,
        student_id=model.student_id,
        seat_id=model.seat_id,
        room_id=model.room_id,
        start_at=model.start_at,
        end_at=model.end_at,
        status=model.status,
    )


def to_sign_code(model: RoomSignCodeModel) -> RoomSignCode:
    return RoomSignCode(
        id=model.id,
        room_id=model.room_id,
        sign_date=model.sign_date,
        code=model.code,
    )


def to_violation(model: ViolationRecordModel) -> ViolationRecord:
    return ViolationRecord(
        id=model.id,
        student_id=model.student_id,
        reservation_id=model.reservation_id,
        violation_type=model.violation_type,
        occurred_at=model.occurred_at,
        description=model.description,
    )


def to_notification(model: NotificationRecordModel) -> NotificationRecord:
    return NotificationRecord(
        id=model.id,
        receiver_id=model.receiver_id,
        reservation_id=model.reservation_id,
        type=model.type,
        title=model.title,
        content=model.content,
        status=model.status,
        created_at=model.created_at,
    )


def to_audit_log(model: AuditLogModel) -> AuditLogRecord:
    return AuditLogRecord(
        id=model.id,
        actor_id=model.actor_id,
        action=model.action,
        target_type=model.target_type,
        target_id=model.target_id,
        detail=model.detail,
        created_at=model.created_at,
    )
