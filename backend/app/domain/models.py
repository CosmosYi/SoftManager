from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time


ENABLED = "ENABLED"
DISABLED = "DISABLED"


@dataclass(frozen=True)
class User:
    id: int
    username: str
    password: str
    department_id: int
    roles: tuple[str, ...] = ("student",)
    real_name: str = ""
    user_type: str = "STUDENT"
    status: str = ENABLED
    credit_score: int = 100


@dataclass(frozen=True)
class StudyRoom:
    id: int
    name: str
    campus: str
    building: str
    room_no: str
    open_scope: str = "ALL"
    owner_department_id: int | None = None
    status: str = ENABLED


@dataclass(frozen=True)
class Seat:
    id: int
    room_id: int
    seat_no: str
    near_power: bool = False
    near_window: bool = False
    status: str = ENABLED


@dataclass(frozen=True)
class OpeningRule:
    room_id: int
    open_start: time
    open_end: time
    status: str = ENABLED


@dataclass(frozen=True)
class OpeningRuleSummary:
    room_id: int
    room_name: str
    open_start: time
    open_end: time
    status: str = ENABLED


@dataclass
class Reservation:
    id: int
    student_id: int
    seat_id: int
    room_id: int
    start_at: datetime
    end_at: datetime
    status: str = "PENDING_SIGN_IN"


@dataclass
class ReservationSlot:
    reservation_id: int
    seat_id: int
    slot_start: datetime
    slot_end: datetime


@dataclass
class RoomSignCode:
    id: int
    room_id: int
    sign_date: date
    code: str


@dataclass
class ViolationRecord:
    id: int
    student_id: int
    reservation_id: int
    violation_type: str
    occurred_at: datetime
    description: str


@dataclass
class NotificationRecord:
    id: int
    receiver_id: int
    reservation_id: int
    type: str
    title: str
    content: str
    status: str
    created_at: datetime


@dataclass
class AuditLogRecord:
    id: int
    actor_id: int
    action: str
    target_type: str
    target_id: int
    detail: str
    created_at: datetime


@dataclass(frozen=True)
class SessionRecord:
    token: str
    user_id: int
    created_at: datetime
    expires_at: datetime


@dataclass
class InMemoryData:
    users: dict[int, User] = field(default_factory=dict)
    rooms: dict[int, StudyRoom] = field(default_factory=dict)
    seats: dict[int, Seat] = field(default_factory=dict)
    opening_rules: dict[int, OpeningRule] = field(default_factory=dict)
    reservations: dict[int, Reservation] = field(default_factory=dict)
    slots: dict[tuple[int, datetime], ReservationSlot] = field(default_factory=dict)
    sign_codes: dict[tuple[int, date], RoomSignCode] = field(default_factory=dict)
    violations: dict[int, ViolationRecord] = field(default_factory=dict)
    notifications: dict[int, NotificationRecord] = field(default_factory=dict)
    audit_logs: dict[int, AuditLogRecord] = field(default_factory=dict)
    sessions: dict[str, SessionRecord] = field(default_factory=dict)
    role_permissions: dict[str, tuple[str, ...]] = field(default_factory=dict)
    system_parameters: dict[str, str] = field(default_factory=dict)
    next_reservation_id: int = 1
    next_sign_code_id: int = 1
    next_violation_id: int = 1
    next_notification_id: int = 1
    next_audit_log_id: int = 1
    next_room_id: int = 100
    next_seat_id: int = 1000
