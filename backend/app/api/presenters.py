from __future__ import annotations

from collections.abc import Mapping

from app.api.schemas import (
    AuditLogItem,
    NotificationItem,
    OpeningRuleAdminItem,
    ReservationItem,
    RoomItem,
    SeatAdminItem,
    SeatSearchItem,
    SignCodeItem,
    UserAdminItem,
    ViolationItem,
)
from app.domain import (
    AuditLogRecord,
    NotificationRecord,
    OpeningRule,
    OpeningRuleSummary,
    Reservation,
    RoomSignCode,
    Seat,
    StudyRoom,
    ViolationRecord,
)
from app.domain.ports import PresenterRepository


def seat_search_item(repo: PresenterRepository, seat: Seat) -> dict[str, object]:
    room = repo.get_room(seat.room_id)
    return SeatSearchItem(
        seatId=seat.id,
        seatNo=seat.seat_no,
        roomId=seat.room_id,
        roomName=room.name if room else "",
        campus=room.campus if room else "",
        building=room.building if room else "",
        roomNo=room.room_no if room else "",
        nearPower=seat.near_power,
        nearWindow=seat.near_window,
    ).model_dump()


def reservation_item(repo: PresenterRepository, reservation: Reservation) -> dict[str, object]:
    seat = repo.get_seat(reservation.seat_id)
    room = repo.get_room(reservation.room_id)
    return ReservationItem(
        reservationId=reservation.id,
        studentId=reservation.student_id,
        seatId=reservation.seat_id,
        seatNo=seat.seat_no if seat else "",
        roomId=reservation.room_id,
        roomName=room.name if room else "",
        campus=room.campus if room else "",
        building=room.building if room else "",
        roomNo=room.room_no if room else "",
        startTime=reservation.start_at,
        endTime=reservation.end_at,
        status=reservation.status,
    ).model_dump()


def notification_item(notification: NotificationRecord) -> dict[str, object]:
    return NotificationItem(
        id=notification.id,
        receiverId=notification.receiver_id,
        reservationId=notification.reservation_id,
        type=notification.type,
        title=notification.title,
        content=notification.content,
        status=notification.status,
        createdAt=notification.created_at,
    ).model_dump()


def admin_room_item(room: StudyRoom, opening_rule: OpeningRule | None = None) -> dict[str, object]:
    return RoomItem(
        id=room.id,
        name=room.name,
        campus=room.campus,
        building=room.building,
        roomNo=room.room_no,
        openScope=room.open_scope,
        ownerDepartmentId=room.owner_department_id,
        status=room.status,
        openStart=opening_rule.open_start.strftime("%H:%M:%S") if opening_rule else None,
        openEnd=opening_rule.open_end.strftime("%H:%M:%S") if opening_rule else None,
    ).model_dump()


def admin_seat_item(seat: Seat) -> dict[str, object]:
    return SeatAdminItem(
        id=seat.id,
        roomId=seat.room_id,
        seatNo=seat.seat_no,
        nearPower=seat.near_power,
        nearWindow=seat.near_window,
        status=seat.status,
    ).model_dump()


def opening_rule_item(item: OpeningRuleSummary) -> dict[str, object]:
    return OpeningRuleAdminItem(
        roomId=item.room_id,
        roomName=item.room_name,
        openStart=item.open_start,
        openEnd=item.open_end,
        status=item.status,
    ).model_dump()


def sign_code_item(sign_code: RoomSignCode) -> dict[str, object]:
    return SignCodeItem(
        id=sign_code.id,
        roomId=sign_code.room_id,
        date=sign_code.sign_date,
        code=sign_code.code,
    ).model_dump()


def violation_item(violation: ViolationRecord) -> dict[str, object]:
    return ViolationItem(
        id=violation.id,
        studentId=violation.student_id,
        reservationId=violation.reservation_id,
        violationType=violation.violation_type,
        occurredAt=violation.occurred_at,
        description=violation.description,
    ).model_dump()


def user_admin_item(item: Mapping[str, object]) -> dict[str, object]:
    return UserAdminItem(**item).model_dump()


def audit_log_item(item: Mapping[str, object] | AuditLogRecord) -> dict[str, object]:
    if isinstance(item, AuditLogRecord):
        return AuditLogItem(
            id=item.id,
            actorId=item.actor_id,
            action=item.action,
            targetType=item.target_type,
            targetId=item.target_id,
            detail=item.detail,
            createdAt=item.created_at,
        ).model_dump()
    return AuditLogItem(**item).model_dump()


__all__ = [
    "admin_room_item",
    "admin_seat_item",
    "audit_log_item",
    "notification_item",
    "opening_rule_item",
    "reservation_item",
    "seat_search_item",
    "sign_code_item",
    "user_admin_item",
    "violation_item",
]
