from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.domain import ENABLED


class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    department_id: Mapped[int] = mapped_column(Integer)
    roles: Mapped[str] = mapped_column(String(255), default="student")
    real_name: Mapped[str] = mapped_column(String(64), default="")
    user_type: Mapped[str] = mapped_column(String(32), default="STUDENT")
    status: Mapped[str] = mapped_column(String(32), default=ENABLED)
    credit_score: Mapped[int] = mapped_column(Integer, default=100)


class StudyRoomModel(Base):
    __tablename__ = "study_rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    campus: Mapped[str] = mapped_column(String(64))
    building: Mapped[str] = mapped_column(String(64))
    room_no: Mapped[str] = mapped_column(String(64))
    open_scope: Mapped[str] = mapped_column(String(32), default="ALL")
    owner_department_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=ENABLED)


class SeatModel(Base):
    __tablename__ = "seats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("study_rooms.id"))
    seat_no: Mapped[str] = mapped_column(String(64))
    near_power: Mapped[bool] = mapped_column(Boolean, default=False)
    near_window: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(32), default=ENABLED)


class OpeningRuleModel(Base):
    __tablename__ = "opening_rules"

    room_id: Mapped[int] = mapped_column(ForeignKey("study_rooms.id"), primary_key=True)
    open_start: Mapped[time] = mapped_column(Time)
    open_end: Mapped[time] = mapped_column(Time)
    status: Mapped[str] = mapped_column(String(32), default=ENABLED)


class ReservationModel(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id"))
    room_id: Mapped[int] = mapped_column(ForeignKey("study_rooms.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime)
    end_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(32), default="PENDING_SIGN_IN")


class ReservationSlotModel(Base):
    __tablename__ = "reservation_slots"
    __table_args__ = (UniqueConstraint("seat_id", "slot_start", name="uq_reservation_slot_seat_start"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_id: Mapped[int] = mapped_column(ForeignKey("reservations.id"))
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id"))
    slot_start: Mapped[datetime] = mapped_column(DateTime)
    slot_end: Mapped[datetime] = mapped_column(DateTime)


class RoomSignCodeModel(Base):
    __tablename__ = "room_sign_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("study_rooms.id"))
    sign_date: Mapped[date] = mapped_column(Date)
    code: Mapped[str] = mapped_column(String(16))


class ViolationRecordModel(Base):
    __tablename__ = "violation_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reservation_id: Mapped[int] = mapped_column(ForeignKey("reservations.id"))
    violation_type: Mapped[str] = mapped_column(String(32))
    occurred_at: Mapped[datetime] = mapped_column(DateTime)
    description: Mapped[str] = mapped_column(String(255))


class NotificationRecordModel(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    receiver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reservation_id: Mapped[int] = mapped_column(ForeignKey("reservations.id"))
    type: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(128))
    content: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime)


class AuditLogModel(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(64))
    target_type: Mapped[str] = mapped_column(String(64))
    target_id: Mapped[int] = mapped_column(Integer)
    detail: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime)


class SessionModel(Base):
    __tablename__ = "sessions"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class RolePermissionModel(Base):
    __tablename__ = "role_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role: Mapped[str] = mapped_column(String(64), index=True)
    permission: Mapped[str] = mapped_column(String(128))


class SystemParameterModel(Base):
    __tablename__ = "system_parameters"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[str] = mapped_column(String(255))
