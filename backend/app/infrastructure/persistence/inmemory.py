from __future__ import annotations

from datetime import datetime, time
import secrets
from threading import RLock

from app.domain import AuditLogRecord, InMemoryData, NotificationRecord, OpeningRule, Reservation, ReservationSlot, RoomSignCode, Seat, SessionRecord, StudyRoom, User, ViolationRecord
from app.infrastructure.security.jwt import hash_password, verify_password


class InMemoryRepository:
    def __init__(self) -> None:
        self.data = InMemoryData()
        self._lock = RLock()

    def get_user(self, user_id: int) -> User | None:
        return self.data.users.get(user_id)

    def get_user_by_username(self, username: str) -> User | None:
        return next((user for user in self.data.users.values() if user.username == username), None)

    def authenticate_user(self, username: str, password: str) -> User | None:
        user = self.get_user_by_username(username)
        if user is None or not verify_password(password, user.password):
            return None
        return user

    def create_session(self, user_id: int, created_at: datetime, expires_at: datetime) -> str:
        token = secrets.token_hex(16)
        self.data.sessions[token] = SessionRecord(
            token=token,
            user_id=user_id,
            created_at=created_at,
            expires_at=expires_at,
        )
        return token

    def get_user_by_token(self, token: str, now: datetime) -> User | None:
        session = self.data.sessions.get(token)
        if session is None:
            return None
        if session.expires_at <= now:
            self.data.sessions.pop(token, None)
            return None
        return self.get_user(session.user_id)

    def get_permissions_for_user(self, user_id: int) -> list[str]:
        user = self.get_user(user_id)
        if user is None:
            return []
        permissions: set[str] = set()
        for role in user.roles:
            permissions.update(self.data.role_permissions.get(role, ()))
        return sorted(permissions)

    def list_roles(self) -> dict[str, list[str]]:
        return {role: list(permissions) for role, permissions in self.data.role_permissions.items()}

    def update_role_permissions(self, role: str, permissions: list[str]) -> tuple[str, list[str]]:
        self.data.role_permissions[role] = tuple(permissions)
        return role, permissions

    def update_user_roles(self, user_id: int, roles: list[str]) -> User | None:
        user = self.data.users.get(user_id)
        if user is None:
            return None
        updated = User(
            id=user.id,
            username=user.username,
            password=user.password,
            department_id=user.department_id,
            roles=tuple(roles),
            real_name=user.real_name,
            user_type=user.user_type,
            status=user.status,
        )
        self.data.users[user_id] = updated
        return updated

    def list_users(self) -> list[User]:
        return sorted(self.data.users.values(), key=lambda item: item.id)

    def create_user(
        self,
        username: str,
        password: str,
        department_id: int,
        roles: list[str],
        real_name: str,
        user_type: str,
        status: str,
        credit_score: int = 100,
    ) -> User:
        with self._lock:
            if self.get_user_by_username(username) is not None:
                raise ValueError("username_exists")
            next_user_id = max(self.data.users.keys(), default=0) + 1
            user = User(
                id=next_user_id,
                username=username,
                password=hash_password(password),
                department_id=department_id,
                roles=tuple(roles),
                real_name=real_name,
                user_type=user_type,
                status=status,
                credit_score=credit_score,
            )
            self.data.users[user.id] = user
            return user

    def update_user(self, user_id: int, department_id: int, status: str, real_name: str) -> User | None:
        user = self.data.users.get(user_id)
        if user is None:
            return None
        updated = User(
            id=user.id,
            username=user.username,
            password=user.password,
            department_id=department_id,
            roles=user.roles,
            real_name=real_name,
            user_type=user.user_type,
            status=status,
            credit_score=user.credit_score,
        )
        self.data.users[user_id] = updated
        return updated

    def update_user_credit_score(self, user_id: int, credit_score: int) -> User | None:
        """更新用户信用分"""
        user = self.data.users.get(user_id)
        if user is None:
            return None
        updated = User(
            id=user.id,
            username=user.username,
            password=user.password,
            department_id=user.department_id,
            roles=user.roles,
            real_name=user.real_name,
            user_type=user.user_type,
            status=user.status,
            credit_score=max(0, min(100, credit_score)),  # 限制在 0-100 之间
        )
        self.data.users[user_id] = updated
        return updated

    def get_room(self, room_id: int) -> StudyRoom | None:
        return self.data.rooms.get(room_id)

    def list_rooms(self) -> list[StudyRoom]:
        return list(self.data.rooms.values())

    def create_room(self, room: StudyRoom) -> StudyRoom:
        with self._lock:
            room = StudyRoom(
                id=self.data.next_room_id,
                name=room.name,
                campus=room.campus,
                building=room.building,
                room_no=room.room_no,
                open_scope=room.open_scope,
                owner_department_id=room.owner_department_id,
                status=room.status,
            )
            self.data.next_room_id += 1
            self.data.rooms[room.id] = room
            self.data.opening_rules[room.id] = OpeningRule(room_id=room.id, open_start=time(7, 0), open_end=time(22, 0))
            return room

    def update_room(self, room_id: int, room: StudyRoom) -> StudyRoom | None:
        with self._lock:
            existing = self.data.rooms.get(room_id)
            if existing is None:
                return None
            updated = StudyRoom(
                id=room_id,
                name=room.name,
                campus=room.campus,
                building=room.building,
                room_no=room.room_no,
                open_scope=room.open_scope,
                owner_department_id=room.owner_department_id,
                status=room.status,
            )
            self.data.rooms[room_id] = updated
            return updated

    def update_room_status(self, room_id: int, status: str) -> StudyRoom | None:
        with self._lock:
            existing = self.data.rooms.get(room_id)
            if existing is None:
                return None
            updated = StudyRoom(
                id=existing.id,
                name=existing.name,
                campus=existing.campus,
                building=existing.building,
                room_no=existing.room_no,
                open_scope=existing.open_scope,
                owner_department_id=existing.owner_department_id,
                status=status,
            )
            self.data.rooms[room_id] = updated
            return updated

    def update_opening_rule(self, room_id: int, rule: OpeningRule) -> OpeningRule | None:
        with self._lock:
            existing = self.data.opening_rules.get(room_id)
            if existing is None:
                return None
            updated = OpeningRule(
                room_id=room_id,
                open_start=rule.open_start,
                open_end=rule.open_end,
                status=rule.status,
            )
            self.data.opening_rules[room_id] = updated
            return updated

    def get_seat(self, seat_id: int) -> Seat | None:
        return self.data.seats.get(seat_id)

    def list_seats(self) -> list[Seat]:
        return list(self.data.seats.values())

    def list_seats_by_room(self, room_id: int | None = None) -> list[Seat]:
        seats = self.list_seats()
        if room_id is None:
            return seats
        return [seat for seat in seats if seat.room_id == room_id]

    def create_seat(self, seat: Seat) -> Seat:
        with self._lock:
            seat = Seat(
                id=self.data.next_seat_id,
                room_id=seat.room_id,
                seat_no=seat.seat_no,
                near_power=seat.near_power,
                near_window=seat.near_window,
                status=seat.status,
            )
            self.data.next_seat_id += 1
            self.data.seats[seat.id] = seat
            return seat

    def update_seat(self, seat_id: int, seat: Seat) -> Seat | None:
        with self._lock:
            existing = self.data.seats.get(seat_id)
            if existing is None:
                return None
            updated = Seat(
                id=seat_id,
                room_id=seat.room_id,
                seat_no=seat.seat_no,
                near_power=seat.near_power,
                near_window=seat.near_window,
                status=seat.status,
            )
            self.data.seats[seat_id] = updated
            return updated

    def update_seat_status(self, seat_id: int, status: str) -> Seat | None:
        with self._lock:
            existing = self.data.seats.get(seat_id)
            if existing is None:
                return None
            updated = Seat(
                id=existing.id,
                room_id=existing.room_id,
                seat_no=existing.seat_no,
                near_power=existing.near_power,
                near_window=existing.near_window,
                status=status,
            )
            self.data.seats[seat_id] = updated
            return updated

    def get_opening_rule(self, room_id: int) -> OpeningRule | None:
        return self.data.opening_rules.get(room_id)

    def list_opening_rules(self) -> list[OpeningRule]:
        return list(self.data.opening_rules.values())

    def has_slot(self, seat_id: int, slot_start) -> bool:
        return (seat_id, slot_start) in self.data.slots

    def has_reservation_overlap(self, seat_id: int, start_at, end_at) -> bool:
        return any(
            reservation.seat_id == seat_id
            and start_at < reservation.end_at
            and end_at > reservation.start_at
            for reservation in self.data.reservations.values()
        )

    def get_conflicted_seat_ids(self, start_at, end_at) -> set[int]:
        """批量获取有冲突的座位ID"""
        return {
            reservation.seat_id
            for reservation in self.data.reservations.values()
            if reservation.status in ("PENDING_SIGN_IN", "SIGNED_IN")
            and start_at < reservation.end_at
            and end_at > reservation.start_at
        }

    def create_reservation(self, reservation: Reservation, slots: list[ReservationSlot]) -> Reservation:
        with self._lock:
            if self.has_reservation_overlap(reservation.seat_id, reservation.start_at, reservation.end_at):
                raise ValueError("slot_conflict")

            for slot in slots:
                if (slot.seat_id, slot.slot_start) in self.data.slots:
                    raise ValueError("slot_conflict")

            reservation.id = self.data.next_reservation_id
            self.data.next_reservation_id += 1
            self.data.reservations[reservation.id] = reservation

            for slot in slots:
                slot.reservation_id = reservation.id
                self.data.slots[(slot.seat_id, slot.slot_start)] = slot

            return reservation

    def list_reservations_by_student(self, student_id: int) -> list[Reservation]:
        return sorted(
            [reservation for reservation in self.data.reservations.values() if reservation.student_id == student_id],
            key=lambda item: item.start_at,
        )

    def list_reservations(self) -> list[Reservation]:
        return sorted(self.data.reservations.values(), key=lambda item: item.start_at, reverse=True)

    def list_reservations_page(self, limit: int, offset: int) -> list[Reservation]:
        return self.list_reservations()[offset : offset + limit]

    def count_reservations(self) -> int:
        return len(self.data.reservations)

    def get_reservation(self, reservation_id: int) -> Reservation | None:
        return self.data.reservations.get(reservation_id)

    def cancel_reservation(self, reservation_id: int, status: str) -> Reservation | None:
        with self._lock:
            reservation = self.data.reservations.get(reservation_id)
            if reservation is None:
                return None
            reservation.status = status
            self.data.slots = {
                key: slot for key, slot in self.data.slots.items() if slot.reservation_id != reservation_id
            }
            return reservation

    def update_reservation_status(self, reservation_id: int, status: str) -> Reservation | None:
        with self._lock:
            reservation = self.data.reservations.get(reservation_id)
            if reservation is None:
                return None
            reservation.status = status
            return reservation

    def list_pending_reservations(self) -> list[Reservation]:
        return [
            reservation
            for reservation in self.data.reservations.values()
            if reservation.status == "PENDING_SIGN_IN"
        ]

    def create_or_update_sign_code(self, room_id: int, sign_date, code: str) -> RoomSignCode:
        with self._lock:
            key = (room_id, sign_date)
            existing = self.data.sign_codes.get(key)
            if existing:
                existing.code = code
                return existing
            sign_code = RoomSignCode(
                id=self.data.next_sign_code_id,
                room_id=room_id,
                sign_date=sign_date,
                code=code,
            )
            self.data.next_sign_code_id += 1
            self.data.sign_codes[key] = sign_code
            return sign_code

    def get_sign_code(self, room_id: int, sign_date) -> RoomSignCode | None:
        return self.data.sign_codes.get((room_id, sign_date))

    def create_violation(self, violation: ViolationRecord) -> ViolationRecord:
        with self._lock:
            violation.id = self.data.next_violation_id
            self.data.next_violation_id += 1
            self.data.violations[violation.id] = violation
            return violation

    def list_violations(self) -> list[ViolationRecord]:
        return sorted(self.data.violations.values(), key=lambda item: item.occurred_at)

    def list_violations_page(self, limit: int, offset: int) -> list[ViolationRecord]:
        return self.list_violations()[offset : offset + limit]

    def count_violations(self) -> int:
        return len(self.data.violations)

    def has_notification(self, reservation_id: int, notification_type: str) -> bool:
        return any(
            notification.reservation_id == reservation_id and notification.type == notification_type
            for notification in self.data.notifications.values()
        )

    def create_notification(self, notification: NotificationRecord) -> NotificationRecord:
        with self._lock:
            notification.id = self.data.next_notification_id
            self.data.next_notification_id += 1
            self.data.notifications[notification.id] = notification
            return notification

    def list_notifications_by_receiver(self, receiver_id: int) -> list[NotificationRecord]:
        return sorted(
            [
                notification
                for notification in self.data.notifications.values()
                if notification.receiver_id == receiver_id
            ],
            key=lambda item: item.created_at,
            reverse=True,
        )

    def list_all_notifications(
        self,
        receiver_id: int | None = None,
        notification_type: str | None = None,
    ) -> list[NotificationRecord]:
        notifications = list(self.data.notifications.values())
        if receiver_id is not None:
            notifications = [item for item in notifications if item.receiver_id == receiver_id]
        if notification_type is not None:
            notifications = [item for item in notifications if item.type == notification_type]
        return sorted(notifications, key=lambda item: item.created_at, reverse=True)

    def create_audit_log(self, audit_log: AuditLogRecord) -> AuditLogRecord:
        with self._lock:
            audit_log.id = self.data.next_audit_log_id
            self.data.next_audit_log_id += 1
            self.data.audit_logs[audit_log.id] = audit_log
            return audit_log

    def list_audit_logs(self, actor_id: int | None = None, action: str | None = None) -> list[AuditLogRecord]:
        items = list(self.data.audit_logs.values())
        if actor_id is not None:
            items = [item for item in items if item.actor_id == actor_id]
        if action is not None:
            items = [item for item in items if item.action == action]
        return sorted(items, key=lambda item: item.created_at, reverse=True)

    def list_audit_logs_page(
        self,
        limit: int,
        offset: int,
        actor_id: int | None = None,
        action: str | None = None,
    ) -> list[AuditLogRecord]:
        return self.list_audit_logs(actor_id=actor_id, action=action)[offset : offset + limit]

    def count_audit_logs(self, actor_id: int | None = None, action: str | None = None) -> int:
        return len(self.list_audit_logs(actor_id=actor_id, action=action))

    def list_system_parameters(self) -> dict[str, str]:
        return dict(self.data.system_parameters)

    def update_system_parameter(self, key: str, value: str) -> tuple[str, str]:
        self.data.system_parameters[key] = value
        return key, value


def seed_repository(repo: InMemoryRepository) -> None:
    repo.data.role_permissions = {
        "student": ("reservation:self",),
        "admin": (
            "room:view",
            "room:manage",
            "seat:view",
            "seat:manage",
            "reservation:view",
            "reservation:operate",
            "violation:view",
        ),
        "sysadmin": (
            "room:view",
            "room:manage",
            "seat:view",
            "seat:manage",
            "reservation:view",
            "reservation:operate",
            "violation:view",
            "rbac:manage",
            "system:param",
        ),
    }
    repo.data.system_parameters = {
        "max_reservation_hours": "4",
        "remind_before_minutes": "15",
        "late_remind_minutes": "10",
        "auto_cancel_minutes": "15",
        "agent_auto_reserve_enabled": "1",
        "agent_auto_reserve_auto_confirm_enabled": "1",
    }
    repo.data.users = {
        1: User(id=1, username="student001", password=hash_password("pass123"), department_id=1, roles=("student",), real_name="学生甲"),
        2: User(id=2, username="student002", password=hash_password("pass123"), department_id=2, roles=("student",), real_name="学生乙"),
        900: User(id=900, username="admin001", password=hash_password("admin123"), department_id=1, roles=("admin",), real_name="管理员甲", user_type="ADMIN"),
        901: User(id=901, username="sysadmin", password=hash_password("admin123"), department_id=1, roles=("sysadmin",), real_name="系统管理员", user_type="ADMIN"),
    }
    repo.data.rooms = {
        10: StudyRoom(
            id=10,
            name="图书馆三楼自习室",
            campus="主校区",
            building="图书馆",
            room_no="3F",
            open_scope="ALL",
        ),
        20: StudyRoom(
            id=20,
            name="软件学院专用自习室",
            campus="主校区",
            building="信息楼",
            room_no="B203",
            open_scope="DEPARTMENT",
            owner_department_id=1,
        ),
    }
    repo.data.seats = {
        101: Seat(id=101, room_id=10, seat_no="A-01", near_power=True, near_window=False),
        102: Seat(id=102, room_id=10, seat_no="A-02", near_power=False, near_window=True),
        201: Seat(id=201, room_id=20, seat_no="S-01", near_power=True, near_window=True),
    }
    repo.data.opening_rules = {
        10: OpeningRule(room_id=10, open_start=time(7, 0), open_end=time(22, 0)),
        20: OpeningRule(room_id=20, open_start=time(7, 0), open_end=time(22, 0)),
    }
