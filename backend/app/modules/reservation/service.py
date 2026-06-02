from __future__ import annotations

from datetime import datetime, timedelta

from loguru import logger

from app.core.parameters import read_int_parameter
from app.domain import ENABLED, Reservation, ReservationSlot, Seat
from app.infrastructure.persistence.inmemory import InMemoryRepository

MAX_ADVANCE_RESERVATION_DAYS = 1


class ReservationError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ReservationService:
    def __init__(
        self,
        repo: InMemoryRepository,
        max_reservation_hours: int = 4,
        lock=None,
        now_provider=None,
    ) -> None:
        self.repo = repo
        self.max_reservation_hours = max_reservation_hours
        self.lock = lock
        self.now_provider = now_provider or datetime.now

    def search_available_seats(
        self,
        student_id: int,
        start_at: datetime,
        end_at: datetime,
        near_power: bool | None = None,
        near_window: bool | None = None,
        campus: str | None = None,
        room_id: int | None = None,
    ) -> list[Seat]:
        self._validate_student(student_id)
        self._validate_time_range(start_at, end_at)
        self._validate_not_in_past(start_at)
        self._validate_advance_window(start_at)

        user = self.repo.get_user(student_id)
        if not user:
            return []

        conflicted_seat_ids = self.repo.get_conflicted_seat_ids(start_at, end_at)
        opening_rules = {rule.room_id: rule for rule in self.repo.list_opening_rules()}
        rooms = {room.id: room for room in self.repo.list_rooms()}

        result: list[Seat] = []
        for seat in self.repo.list_seats():
            if seat.status != ENABLED:
                continue
            if near_power is not None and seat.near_power != near_power:
                continue
            if near_window is not None and seat.near_window != near_window:
                continue

            room = rooms.get(seat.room_id)
            if not room or room.status != ENABLED:
                continue
            if campus and room.campus != campus:
                continue
            if room_id is not None and room.id != room_id:
                continue
            if room.open_scope != "ALL" and room.owner_department_id != user.department_id:
                continue

            rule = opening_rules.get(seat.room_id)
            if not rule or rule.status != ENABLED:
                continue
            if not (rule.open_start <= start_at.time() and end_at.time() <= rule.open_end):
                continue

            if seat.id in conflicted_seat_ids:
                continue
            result.append(seat)

        return sorted(result, key=lambda item: item.seat_no)

    def create_reservation(
        self,
        student_id: int,
        seat_id: int,
        start_at: datetime,
        end_at: datetime,
    ) -> Reservation:
        self._validate_student(student_id)
        self._validate_time_range(start_at, end_at)
        self._validate_duration(start_at, end_at)
        self._validate_not_in_past(start_at)
        self._validate_advance_window(start_at)

        user = self.repo.get_user(student_id)
        if user and user.credit_score < 60:
            raise ReservationError(f"信用分不足（当前 {user.credit_score} 分，需要至少 60 分）", 403)

        seat = self.repo.get_seat(seat_id)
        if seat is None or seat.status != ENABLED:
            raise ReservationError("座位不存在或不可用", 404)
        if not self._can_student_use_seat(student_id, seat):
            raise ReservationError("该自习室仅对所属院系开放", 403)
        if not self._is_room_open(seat.room_id, start_at, end_at):
            raise ReservationError("所选时间不在自习室开放时间内")

        if self.lock:
            from app.infrastructure.lock.distributed import LockKeys

            lock_key = LockKeys.reservation_create(seat_id, start_at.date().isoformat(), start_at.strftime("%H:%M"))
            with self.lock.acquire(lock_key, timeout=10, blocking=True, blocking_timeout=3) as acquired:
                if not acquired:
                    raise ReservationError("系统繁忙，请稍后重试", 503)
                return self._do_create_reservation(student_id, seat_id, seat, start_at, end_at)

        return self._do_create_reservation(student_id, seat_id, seat, start_at, end_at)

    def _do_create_reservation(
        self, student_id: int, seat_id: int, seat: Seat, start_at: datetime, end_at: datetime
    ) -> Reservation:
        slots = self._build_slots(seat_id, start_at, end_at)
        reservation = Reservation(
            id=0,
            student_id=student_id,
            seat_id=seat.id,
            room_id=seat.room_id,
            start_at=start_at,
            end_at=end_at,
        )

        try:
            created = self.repo.create_reservation(reservation, slots)
            logger.info(
                "预约创建成功",
                extra={
                    "event": "reservation_created",
                    "student_id": student_id,
                    "seat_id": seat_id,
                    "reservation_id": created.id,
                    "start_at": str(start_at),
                    "end_at": str(end_at),
                },
            )
            try:
                from app.infrastructure.monitoring.metrics import RESERVATION_CREATED

                RESERVATION_CREATED.inc()
            except Exception:
                pass
            return created
        except ValueError as exc:
            if str(exc) == "slot_conflict":
                logger.warning(
                    "预约冲突",
                    extra={
                        "event": "reservation_conflict",
                        "student_id": student_id,
                        "seat_id": seat_id,
                        "start_at": str(start_at),
                        "end_at": str(end_at),
                    },
                )
                raise ReservationError("该座位在所选时间段已被预约", 409) from exc
            raise

    def list_current_reservations(self, student_id: int) -> list[Reservation]:
        self._validate_student(student_id)
        return [
            reservation
            for reservation in self.repo.list_reservations_by_student(student_id)
            if reservation.status == "PENDING_SIGN_IN"
        ]

    def list_reservation_history(self, student_id: int) -> list[Reservation]:
        self._validate_student(student_id)
        return self.repo.list_reservations_by_student(student_id)

    def cancel_reservation(self, student_id: int, reservation_id: int) -> Reservation:
        self._validate_student(student_id)
        reservation = self.repo.get_reservation(reservation_id)
        if reservation is None:
            raise ReservationError("预约不存在", 404)
        if reservation.student_id != student_id:
            raise ReservationError("不能取消其他学生的预约", 403)
        if reservation.status != "PENDING_SIGN_IN":
            raise ReservationError("当前预约状态不可取消", 400)
        cancelled = self.repo.cancel_reservation(reservation_id, "CANCELLED_BY_STUDENT")
        if cancelled is None:
            raise ReservationError("预约不存在", 404)
        logger.info(
            "预约取消",
            extra={
                "event": "reservation_cancelled",
                "student_id": student_id,
                "reservation_id": reservation_id,
                "reason": "学生主动取消",
            },
        )
        try:
            from app.infrastructure.monitoring.metrics import RESERVATION_CANCELLED

            RESERVATION_CANCELLED.labels(reason="student").inc()
        except Exception:
            pass
        return cancelled

    def _validate_student(self, student_id: int) -> None:
        user = self.repo.get_user(student_id)
        if user is None or user.status != ENABLED:
            raise ReservationError("学生不存在或不可用", 404)

    def _validate_time_range(self, start_at: datetime, end_at: datetime) -> None:
        if start_at >= end_at:
            raise ReservationError("预约结束时间必须晚于开始时间")
        if start_at.date() != end_at.date():
            raise ReservationError("第一版仅支持同日预约")

    def _validate_duration(self, start_at: datetime, end_at: datetime) -> None:
        duration = end_at - start_at
        max_reservation_hours = read_int_parameter(self.repo, "max_reservation_hours", self.max_reservation_hours)
        if duration > timedelta(hours=max_reservation_hours):
            raise ReservationError(f"单次预约不能超过 {max_reservation_hours} 小时")

    def _validate_not_in_past(self, start_at: datetime) -> None:
        if start_at < self.now_provider():
            raise ReservationError("不能预约已经开始或过去的时间段")

    def _validate_advance_window(self, start_at: datetime) -> None:
        latest_reservation_date = self.now_provider().date() + timedelta(days=MAX_ADVANCE_RESERVATION_DAYS)
        if start_at.date() > latest_reservation_date:
            raise ReservationError("最多只能提前一天预约")

    def _can_student_use_seat(self, student_id: int, seat: Seat) -> bool:
        user = self.repo.get_user(student_id)
        room = self.repo.get_room(seat.room_id)
        if user is None or room is None:
            return False
        if room.status != ENABLED:
            return False
        if room.open_scope == "ALL":
            return True
        return room.owner_department_id == user.department_id

    def _is_room_open(self, room_id: int, start_at: datetime, end_at: datetime) -> bool:
        rule = self.repo.get_opening_rule(room_id)
        if rule is None or rule.status != ENABLED:
            return False
        return rule.open_start <= start_at.time() and end_at.time() <= rule.open_end

    def _build_slots(self, seat_id: int, start_at: datetime, end_at: datetime) -> list[ReservationSlot]:
        return [
            ReservationSlot(
                reservation_id=0,
                seat_id=seat_id,
                slot_start=slot_start,
                slot_end=min(slot_start + timedelta(hours=1), end_at),
            )
            for slot_start in self._iter_slot_starts(start_at, end_at)
        ]

    def _iter_slot_starts(self, start_at: datetime, end_at: datetime):
        current = start_at
        while current < end_at:
            yield current
            current += timedelta(hours=1)


__all__ = ["ReservationError", "ReservationService"]
