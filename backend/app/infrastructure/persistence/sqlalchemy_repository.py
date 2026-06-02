from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path
import tempfile
from threading import RLock
from uuid import uuid4

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Time, UniqueConstraint, create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.domain import AuditLogRecord, ENABLED, OpeningRule, Reservation, ReservationSlot, Seat, StudyRoom, User
from app.infrastructure.security.jwt import hash_password, verify_password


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


def _roles_to_text(roles: tuple[str, ...]) -> str:
    return ",".join(roles)


def _text_to_roles(roles: str) -> tuple[str, ...]:
    return tuple(role for role in roles.split(",") if role)


def _to_user(model: UserModel) -> User:
    return User(
        id=model.id,
        username=model.username,
        password=model.password,
        department_id=model.department_id,
        roles=_text_to_roles(model.roles),
        real_name=model.real_name,
        user_type=model.user_type,
        status=model.status,
        credit_score=model.credit_score,
    )


def _to_room(model: StudyRoomModel) -> StudyRoom:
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


def _to_seat(model: SeatModel) -> Seat:
    return Seat(
        id=model.id,
        room_id=model.room_id,
        seat_no=model.seat_no,
        near_power=model.near_power,
        near_window=model.near_window,
        status=model.status,
    )


def _to_opening_rule(model: OpeningRuleModel) -> OpeningRule:
    return OpeningRule(
        room_id=model.room_id,
        open_start=model.open_start,
        open_end=model.open_end,
        status=model.status,
    )


def _to_reservation(model: ReservationModel) -> Reservation:
    return Reservation(
        id=model.id,
        student_id=model.student_id,
        seat_id=model.seat_id,
        room_id=model.room_id,
        start_at=model.start_at,
        end_at=model.end_at,
        status=model.status,
    )


def _to_sign_code(model: RoomSignCodeModel):
    from app.domain import RoomSignCode

    return RoomSignCode(
        id=model.id,
        room_id=model.room_id,
        sign_date=model.sign_date,
        code=model.code,
    )


def _to_violation(model: ViolationRecordModel):
    from app.domain import ViolationRecord

    return ViolationRecord(
        id=model.id,
        student_id=model.student_id,
        reservation_id=model.reservation_id,
        violation_type=model.violation_type,
        occurred_at=model.occurred_at,
        description=model.description,
    )


def _to_notification(model: NotificationRecordModel):
    from app.domain import NotificationRecord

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


def _to_audit_log(model: AuditLogModel):
    return AuditLogRecord(
        id=model.id,
        actor_id=model.actor_id,
        action=model.action,
        target_type=model.target_type,
        target_id=model.target_id,
        detail=model.detail,
        created_at=model.created_at,
    )


class SQLAlchemyRepository:
    def __init__(self, database_url: str) -> None:
        engine_kwargs: dict[str, object] = {}

        if database_url.startswith("sqlite"):
            connect_args = {"check_same_thread": False, "timeout": 10}
            if ":memory:" in database_url:
                # 将测试期的“内存库”重定向到系统临时目录，避免在项目根目录落 sqlite 文件，
                # 同时保留多连接/多线程下更稳定的 file-backed SQLite 行为。
                temp_database = Path(tempfile.gettempdir()) / f"seat-reservation-{uuid4().hex}.db"
                database_url = f"sqlite:///{temp_database}"
            engine_kwargs["connect_args"] = connect_args
        else:
            # MySQL/PostgreSQL 连接池配置
            engine_kwargs.update({
                "pool_size": 20,
                "max_overflow": 10,
                "pool_pre_ping": True,
                "pool_recycle": 3600,
            })

            if database_url.startswith("mysql"):
                engine_kwargs["connect_args"] = {
                    "connect_timeout": 10,
                    "read_timeout": 30,
                    "write_timeout": 30,
                }
            elif database_url.startswith("postgresql"):
                engine_kwargs["connect_args"] = {
                    "connect_timeout": 10,
                }

        self.engine = create_engine(database_url, **engine_kwargs)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(self.engine, expire_on_commit=False)
        self._write_lock = RLock()

    def _session(self) -> Session:
        return self.SessionLocal()

    def get_user(self, user_id: int) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            return _to_user(model) if model else None

    def get_user_by_username(self, username: str) -> User | None:
        with self._session() as session:
            model = session.scalar(select(UserModel).where(UserModel.username == username))
            return _to_user(model) if model else None

    def authenticate_user(self, username: str, password: str) -> User | None:
        user = self.get_user_by_username(username)
        if user is None or not verify_password(password, user.password):
            return None
        return user

    def create_session(self, user_id: int, created_at: datetime, expires_at: datetime) -> str:
        import secrets

        token = secrets.token_hex(16)
        with self._session() as session:
            session.add(SessionModel(token=token, user_id=user_id, created_at=created_at, expires_at=expires_at))
            session.commit()
        return token

    def get_user_by_token(self, token: str, now: datetime) -> User | None:
        with self._session() as session:
            session_model = session.get(SessionModel, token)
            if session_model is None:
                return None
            if session_model.expires_at <= now:
                session.delete(session_model)
                session.commit()
                return None
            user_model = session.get(UserModel, session_model.user_id)
            return _to_user(user_model) if user_model else None

    def get_permissions_for_user(self, user_id: int) -> list[str]:
        user = self.get_user(user_id)
        if user is None:
            return []
        with self._session() as session:
            permissions: set[str] = set()
            for role in user.roles:
                rows = session.scalars(
                    select(RolePermissionModel.permission).where(RolePermissionModel.role == role)
                ).all()
                permissions.update(rows)
            return sorted(permissions)

    def list_roles(self) -> dict[str, list[str]]:
        with self._session() as session:
            result: dict[str, list[str]] = {}
            rows = session.scalars(select(RolePermissionModel)).all()
            for row in rows:
                result.setdefault(row.role, []).append(row.permission)
            return {role: sorted(permissions) for role, permissions in result.items()}

    def update_role_permissions(self, role: str, permissions: list[str]) -> tuple[str, list[str]]:
        with self._session() as session:
            for row in session.scalars(select(RolePermissionModel).where(RolePermissionModel.role == role)).all():
                session.delete(row)
            for permission in permissions:
                session.add(RolePermissionModel(role=role, permission=permission))
            session.commit()
            return role, permissions

    def update_user_roles(self, user_id: int, roles: list[str]) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.roles = _roles_to_text(tuple(roles))
            session.commit()
            return _to_user(model)

    def list_users(self) -> list[User]:
        with self._session() as session:
            return [_to_user(model) for model in session.scalars(select(UserModel).order_by(UserModel.id)).all()]

    def create_user(
        self,
        username: str,
        password: str,
        department_id: int,
        roles: list[str],
        real_name: str,
        user_type: str,
        status: str,
    ) -> User:
        with self._session() as session:
            if session.scalar(select(UserModel.id).where(UserModel.username == username)) is not None:
                raise ValueError("username_exists")
            model = UserModel(
                username=username,
                password=hash_password(password),
                department_id=department_id,
                roles=_roles_to_text(tuple(roles)),
                real_name=real_name,
                user_type=user_type,
                status=status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_user(model)

    def update_user(self, user_id: int, department_id: int, status: str, real_name: str) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.department_id = department_id
            model.status = status
            model.real_name = real_name
            session.commit()
            return _to_user(model)

    def update_user_credit_score(self, user_id: int, credit_score: int) -> User | None:
        """更新用户信用分"""
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.credit_score = max(0, min(100, credit_score))  # 限制在 0-100 之间
            session.commit()
            return _to_user(model)

    def get_room(self, room_id: int) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            return _to_room(model) if model else None

    def list_rooms(self) -> list[StudyRoom]:
        with self._session() as session:
            return [_to_room(model) for model in session.scalars(select(StudyRoomModel)).all()]

    def create_room(self, room: StudyRoom) -> StudyRoom:
        with self._session() as session:
            model = StudyRoomModel(
                name=room.name,
                campus=room.campus,
                building=room.building,
                room_no=room.room_no,
                open_scope=room.open_scope,
                owner_department_id=room.owner_department_id,
                status=room.status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            session.add(OpeningRuleModel(room_id=model.id, open_start=time(7, 0), open_end=time(22, 0)))
            session.commit()
            return _to_room(model)

    def update_room(self, room_id: int, room: StudyRoom) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            if model is None:
                return None
            model.name = room.name
            model.campus = room.campus
            model.building = room.building
            model.room_no = room.room_no
            model.open_scope = room.open_scope
            model.owner_department_id = room.owner_department_id
            model.status = room.status
            session.commit()
            return _to_room(model)

    def update_room_status(self, room_id: int, status: str) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return _to_room(model)

    def update_opening_rule(self, room_id: int, rule: OpeningRule) -> OpeningRule | None:
        with self._session() as session:
            model = session.get(OpeningRuleModel, room_id)
            if model is None:
                return None
            model.open_start = rule.open_start
            model.open_end = rule.open_end
            model.status = rule.status
            session.commit()
            return _to_opening_rule(model)

    def get_seat(self, seat_id: int) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            return _to_seat(model) if model else None

    def list_seats(self) -> list[Seat]:
        with self._session() as session:
            return [_to_seat(model) for model in session.scalars(select(SeatModel)).all()]

    def list_seats_by_room(self, room_id: int | None = None) -> list[Seat]:
        with self._session() as session:
            stmt = select(SeatModel)
            if room_id is not None:
                stmt = stmt.where(SeatModel.room_id == room_id)
            return [_to_seat(model) for model in session.scalars(stmt).all()]

    def create_seat(self, seat: Seat) -> Seat:
        with self._session() as session:
            model = SeatModel(
                room_id=seat.room_id,
                seat_no=seat.seat_no,
                near_power=seat.near_power,
                near_window=seat.near_window,
                status=seat.status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_seat(model)

    def update_seat(self, seat_id: int, seat: Seat) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            if model is None:
                return None
            model.room_id = seat.room_id
            model.seat_no = seat.seat_no
            model.near_power = seat.near_power
            model.near_window = seat.near_window
            model.status = seat.status
            session.commit()
            return _to_seat(model)

    def update_seat_status(self, seat_id: int, status: str) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return _to_seat(model)

    def get_opening_rule(self, room_id: int) -> OpeningRule | None:
        with self._session() as session:
            model = session.get(OpeningRuleModel, room_id)
            return _to_opening_rule(model) if model else None

    def list_opening_rules(self) -> list[OpeningRule]:
        with self._session() as session:
            return [_to_opening_rule(model) for model in session.scalars(select(OpeningRuleModel)).all()]

    def has_reservation_overlap(self, seat_id: int, start_at, end_at) -> bool:
        with self._session() as session:
            return session.scalar(
                select(ReservationModel.id).where(
                    ReservationModel.seat_id == seat_id,
                    ReservationModel.status.in_(["PENDING_SIGN_IN", "SIGNED_IN"]),
                    start_at < ReservationModel.end_at,
                    end_at > ReservationModel.start_at,
                )
            ) is not None

    def get_conflicted_seat_ids(self, start_at, end_at) -> set[int]:
        """批量获取有冲突的座位ID"""
        with self._session() as session:
            result = session.execute(
                select(ReservationModel.seat_id).where(
                    ReservationModel.status.in_(["PENDING_SIGN_IN", "SIGNED_IN"]),
                    start_at < ReservationModel.end_at,
                    end_at > ReservationModel.start_at,
                )
            )
            return {row[0] for row in result}

    def create_reservation(self, reservation: Reservation, slots: list[ReservationSlot]) -> Reservation:
        with self._write_lock:
            if self.has_reservation_overlap(reservation.seat_id, reservation.start_at, reservation.end_at):
                raise ValueError("slot_conflict")
            with self._session() as session:
                try:
                    model = ReservationModel(
                        student_id=reservation.student_id,
                        seat_id=reservation.seat_id,
                        room_id=reservation.room_id,
                        start_at=reservation.start_at,
                        end_at=reservation.end_at,
                        status=reservation.status,
                    )
                    session.add(model)
                    session.flush()
                    for slot in slots:
                        slot_model = ReservationSlotModel(
                            reservation_id=model.id,
                            seat_id=slot.seat_id,
                            slot_start=slot.slot_start,
                            slot_end=slot.slot_end,
                        )
                        session.add(slot_model)
                        session.flush()
                    session.commit()
                    session.refresh(model)
                    return _to_reservation(model)
                except IntegrityError as exc:
                    session.rollback()
                    raise ValueError("slot_conflict") from exc

    def list_reservations_by_student(self, student_id: int) -> list[Reservation]:
        with self._session() as session:
            stmt = select(ReservationModel).where(ReservationModel.student_id == student_id).order_by(ReservationModel.start_at)
            return [_to_reservation(model) for model in session.scalars(stmt).all()]

    def list_reservations(self) -> list[Reservation]:
        """获取所有预约记录"""
        with self._session() as session:
            stmt = select(ReservationModel).order_by(ReservationModel.start_at.desc())
            return [_to_reservation(model) for model in session.scalars(stmt).all()]

    def list_reservations_page(self, limit: int, offset: int) -> list[Reservation]:
        with self._session() as session:
            stmt = select(ReservationModel).order_by(ReservationModel.start_at.desc()).offset(offset).limit(limit)
            return [_to_reservation(model) for model in session.scalars(stmt).all()]

    def count_reservations(self) -> int:
        with self._session() as session:
            return int(session.scalar(select(func.count()).select_from(ReservationModel)) or 0)

    def get_reservation(self, reservation_id: int) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            return _to_reservation(model) if model else None

    def cancel_reservation(self, reservation_id: int, status: str) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            if model is None:
                return None
            model.status = status
            for slot in session.scalars(
                select(ReservationSlotModel).where(ReservationSlotModel.reservation_id == reservation_id)
            ).all():
                session.delete(slot)
            session.commit()
            return _to_reservation(model)

    def update_reservation_status(self, reservation_id: int, status: str) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return _to_reservation(model)

    def list_pending_reservations(self) -> list[Reservation]:
        with self._session() as session:
            stmt = select(ReservationModel).where(ReservationModel.status == "PENDING_SIGN_IN")
            return [_to_reservation(model) for model in session.scalars(stmt).all()]

    def create_or_update_sign_code(self, room_id: int, sign_date, code: str):
        with self._session() as session:
            model = session.scalar(
                select(RoomSignCodeModel).where(
                    RoomSignCodeModel.room_id == room_id,
                    RoomSignCodeModel.sign_date == sign_date,
                )
            )
            if model is None:
                model = RoomSignCodeModel(room_id=room_id, sign_date=sign_date, code=code)
                session.add(model)
            else:
                model.code = code
            session.commit()
            session.refresh(model)
            return _to_sign_code(model)

    def get_sign_code(self, room_id: int, sign_date):
        with self._session() as session:
            model = session.scalar(
                select(RoomSignCodeModel).where(
                    RoomSignCodeModel.room_id == room_id,
                    RoomSignCodeModel.sign_date == sign_date,
                )
            )
            return _to_sign_code(model) if model else None

    def create_violation(self, violation):
        with self._session() as session:
            model = ViolationRecordModel(
                student_id=violation.student_id,
                reservation_id=violation.reservation_id,
                violation_type=violation.violation_type,
                occurred_at=violation.occurred_at,
                description=violation.description,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_violation(model)

    def list_violations(self):
        with self._session() as session:
            stmt = select(ViolationRecordModel).order_by(ViolationRecordModel.occurred_at.desc())
            return [_to_violation(model) for model in session.scalars(stmt).all()]

    def list_violations_page(self, limit: int, offset: int):
        with self._session() as session:
            stmt = select(ViolationRecordModel).order_by(ViolationRecordModel.occurred_at.desc()).offset(offset).limit(limit)
            return [_to_violation(model) for model in session.scalars(stmt).all()]

    def count_violations(self) -> int:
        with self._session() as session:
            return int(session.scalar(select(func.count()).select_from(ViolationRecordModel)) or 0)

    def has_notification(self, reservation_id: int, notification_type: str) -> bool:
        with self._session() as session:
            return session.scalar(
                select(NotificationRecordModel.id).where(
                    NotificationRecordModel.reservation_id == reservation_id,
                    NotificationRecordModel.type == notification_type,
                )
            ) is not None

    def create_notification(self, notification):
        with self._session() as session:
            model = NotificationRecordModel(
                receiver_id=notification.receiver_id,
                reservation_id=notification.reservation_id,
                type=notification.type,
                title=notification.title,
                content=notification.content,
                status=notification.status,
                created_at=notification.created_at,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_notification(model)

    def list_notifications_by_receiver(self, receiver_id: int):
        with self._session() as session:
            stmt = (
                select(NotificationRecordModel)
                .where(NotificationRecordModel.receiver_id == receiver_id)
                .order_by(NotificationRecordModel.created_at.desc())
            )
            return [_to_notification(model) for model in session.scalars(stmt).all()]

    def list_all_notifications(self, receiver_id: int | None = None, notification_type: str | None = None):
        with self._session() as session:
            stmt = select(NotificationRecordModel)
            if receiver_id is not None:
                stmt = stmt.where(NotificationRecordModel.receiver_id == receiver_id)
            if notification_type is not None:
                stmt = stmt.where(NotificationRecordModel.type == notification_type)
            stmt = stmt.order_by(NotificationRecordModel.created_at.desc())
            return [_to_notification(model) for model in session.scalars(stmt).all()]

    def create_audit_log(self, audit_log: AuditLogRecord):
        with self._session() as session:
            model = AuditLogModel(
                actor_id=audit_log.actor_id,
                action=audit_log.action,
                target_type=audit_log.target_type,
                target_id=audit_log.target_id,
                detail=audit_log.detail,
                created_at=audit_log.created_at,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_audit_log(model)

    def list_audit_logs(self, actor_id: int | None = None, action: str | None = None):
        with self._session() as session:
            stmt = select(AuditLogModel)
            if actor_id is not None:
                stmt = stmt.where(AuditLogModel.actor_id == actor_id)
            if action is not None:
                stmt = stmt.where(AuditLogModel.action == action)
            stmt = stmt.order_by(AuditLogModel.created_at.desc())
            return [_to_audit_log(model) for model in session.scalars(stmt).all()]

    def list_audit_logs_page(self, limit: int, offset: int, actor_id: int | None = None, action: str | None = None):
        with self._session() as session:
            stmt = select(AuditLogModel)
            if actor_id is not None:
                stmt = stmt.where(AuditLogModel.actor_id == actor_id)
            if action is not None:
                stmt = stmt.where(AuditLogModel.action == action)
            stmt = stmt.order_by(AuditLogModel.created_at.desc()).offset(offset).limit(limit)
            return [_to_audit_log(model) for model in session.scalars(stmt).all()]

    def count_audit_logs(self, actor_id: int | None = None, action: str | None = None) -> int:
        with self._session() as session:
            stmt = select(func.count()).select_from(AuditLogModel)
            if actor_id is not None:
                stmt = stmt.where(AuditLogModel.actor_id == actor_id)
            if action is not None:
                stmt = stmt.where(AuditLogModel.action == action)
            return int(session.scalar(stmt) or 0)

    def list_system_parameters(self) -> dict[str, str]:
        with self._session() as session:
            return {model.key: model.value for model in session.scalars(select(SystemParameterModel)).all()}

    def update_system_parameter(self, key: str, value: str) -> tuple[str, str]:
        with self._session() as session:
            model = session.get(SystemParameterModel, key)
            if model is None:
                model = SystemParameterModel(key=key, value=value)
                session.add(model)
            else:
                model.value = value
            session.commit()
            return key, value


def create_sqlalchemy_repository(database_url: str) -> SQLAlchemyRepository:
    return SQLAlchemyRepository(database_url)


def seed_sqlalchemy_repository(repo: SQLAlchemyRepository) -> None:
    from app.infrastructure.persistence.inmemory import InMemoryRepository, seed_repository

    memory = InMemoryRepository()
    seed_repository(memory)

    with repo._session() as session:
        existing_user = session.get(UserModel, 1)
        if existing_user is None:
            for user in memory.data.users.values():
                session.add(
                    UserModel(
                        id=user.id,
                        username=user.username,
                        password=user.password,
                        department_id=user.department_id,
                        roles=_roles_to_text(user.roles),
                        real_name=user.real_name,
                        user_type=user.user_type,
                        status=user.status,
                    )
                )
        else:
            demo_passwords = {
                "student001": "pass123",
                "student002": "pass123",
                "admin001": "admin123",
                "sysadmin": "admin123",
            }
            for seeded_user in memory.data.users.values():
                model = session.scalar(select(UserModel).where(UserModel.username == seeded_user.username))
                if model is None:
                    session.add(
                        UserModel(
                            id=seeded_user.id,
                            username=seeded_user.username,
                            password=seeded_user.password,
                            department_id=seeded_user.department_id,
                            roles=_roles_to_text(seeded_user.roles),
                            real_name=seeded_user.real_name,
                            user_type=seeded_user.user_type,
                            status=seeded_user.status,
                        )
                    )
                    continue

                expected_password = demo_passwords.get(seeded_user.username)
                if expected_password and not verify_password(expected_password, model.password):
                    model.password = seeded_user.password
                model.department_id = seeded_user.department_id
                model.roles = _roles_to_text(seeded_user.roles)
                model.real_name = seeded_user.real_name
                model.user_type = seeded_user.user_type
                model.status = seeded_user.status

            if session.scalar(select(RolePermissionModel.id).limit(1)) is None:
                for role, permissions in memory.data.role_permissions.items():
                    for permission in permissions:
                        session.add(RolePermissionModel(role=role, permission=permission))
            if session.scalar(select(SystemParameterModel.key).limit(1)) is None:
                for key, value in memory.data.system_parameters.items():
                    session.add(SystemParameterModel(key=key, value=value))
            session.commit()
            return

        for room in memory.data.rooms.values():
            session.add(
                StudyRoomModel(
                    id=room.id,
                    name=room.name,
                    campus=room.campus,
                    building=room.building,
                    room_no=room.room_no,
                    open_scope=room.open_scope,
                    owner_department_id=room.owner_department_id,
                    status=room.status,
                )
            )
        for seat in memory.data.seats.values():
            session.add(
                SeatModel(
                    id=seat.id,
                    room_id=seat.room_id,
                    seat_no=seat.seat_no,
                    near_power=seat.near_power,
                    near_window=seat.near_window,
                    status=seat.status,
                )
            )
        for rule in memory.data.opening_rules.values():
            session.add(
                OpeningRuleModel(
                    room_id=rule.room_id,
                    open_start=rule.open_start,
                    open_end=rule.open_end,
                    status=rule.status,
                )
            )
        for role, permissions in memory.data.role_permissions.items():
            for permission in permissions:
                session.add(RolePermissionModel(role=role, permission=permission))
        for key, value in memory.data.system_parameters.items():
            session.add(SystemParameterModel(key=key, value=value))
        session.commit()
