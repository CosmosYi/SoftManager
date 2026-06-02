from __future__ import annotations

from datetime import date, datetime, timedelta
import random

from loguru import logger

from app.core.parameters import read_int_parameter
from app.domain import Reservation, RoomSignCode, ViolationRecord
from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.modules.reservation.service import ReservationError


class SignInService:
    def __init__(
        self,
        repo: InMemoryRepository,
        sign_in_before_minutes: int = 15,
        auto_cancel_minutes: int = 15,
        now_provider=None,
    ) -> None:
        self.repo = repo
        self.sign_in_before_minutes = sign_in_before_minutes
        self.auto_cancel_minutes = auto_cancel_minutes
        self.now_provider = now_provider or datetime.now

    def generate_room_code(self, room_id: int, sign_date: date) -> RoomSignCode:
        room = self.repo.get_room(room_id)
        if room is None:
            raise ReservationError("自习室不存在", 404)
        code = f"{random.randint(100000, 999999)}"
        return self.repo.create_or_update_sign_code(room_id, sign_date, code)

    def sign_in(self, student_id: int, reservation_id: int, code: str, now: datetime | None = None) -> Reservation:
        current_time = now or self.now_provider()
        reservation = self.repo.get_reservation(reservation_id)
        if reservation is None:
            raise ReservationError("预约不存在", 404)
        if reservation.student_id != student_id:
            raise ReservationError("不能签到其他学生的预约", 403)
        if reservation.status != "PENDING_SIGN_IN":
            raise ReservationError("当前预约状态不可签到")

        earliest = reservation.start_at - timedelta(minutes=self._sign_in_before_minutes())
        latest = reservation.start_at + timedelta(minutes=self._auto_cancel_minutes())
        if current_time < earliest or current_time > latest:
            raise ReservationError("当前不在签到时间窗口内")

        sign_code = self.repo.get_sign_code(reservation.room_id, current_time.date())
        if sign_code is None or sign_code.code != code:
            logger.warning(
                "签到失败：签到码错误",
                extra={
                    "event": "sign_in_failed",
                    "student_id": student_id,
                    "reservation_id": reservation_id,
                    "reason": "invalid_code",
                },
            )
            try:
                from app.infrastructure.monitoring.metrics import SIGN_IN_FAILED

                SIGN_IN_FAILED.labels(reason="invalid_code").inc()
            except Exception:
                pass
            raise ReservationError("签到编码错误")

        updated = self.repo.update_reservation_status(reservation_id, "SIGNED_IN")
        if updated is None:
            raise ReservationError("预约不存在", 404)
        logger.info(
            "签到成功",
            extra={
                "event": "sign_in",
                "student_id": student_id,
                "reservation_id": reservation_id,
                "room_id": reservation.room_id,
            },
        )
        try:
            from app.infrastructure.monitoring.metrics import SIGN_IN_SUCCESS

            SIGN_IN_SUCCESS.inc()
        except Exception:
            pass
        return updated

    def auto_cancel_no_show(self, now: datetime | None = None) -> list[Reservation]:
        current_time = now or self.now_provider()
        auto_cancel_minutes = self._auto_cancel_minutes()
        cancelled: list[Reservation] = []
        for reservation in self.repo.list_pending_reservations():
            if current_time <= reservation.start_at + timedelta(minutes=auto_cancel_minutes):
                continue
            updated = self.repo.cancel_reservation(reservation.id, "NO_SHOW_CANCELLED")
            if updated is None:
                continue

            self.repo.create_violation(
                ViolationRecord(
                    id=0,
                    student_id=reservation.student_id,
                    reservation_id=reservation.id,
                    violation_type="NO_SHOW",
                    occurred_at=current_time,
                    description="预约开始后未在规定时间内签到",
                )
            )

            user = self.repo.get_user(reservation.student_id)
            if user:
                new_score = user.credit_score - 10
                self.repo.update_user_credit_score(reservation.student_id, new_score)
                logger.warning(f"违约扣除信用分：用户 {reservation.student_id} 从 {user.credit_score} 分降至 {new_score} 分")

            logger.warning(
                "违约记录",
                extra={
                    "event": "violation",
                    "student_id": reservation.student_id,
                    "reservation_id": reservation.id,
                    "violation_type": "NO_SHOW",
                },
            )
            try:
                from app.infrastructure.monitoring.metrics import RESERVATION_CANCELLED, VIOLATION_RECORDED

                RESERVATION_CANCELLED.labels(reason="no_show").inc()
                VIOLATION_RECORDED.labels(type="NO_SHOW").inc()
            except Exception:
                pass
            cancelled.append(updated)
        return cancelled

    def list_violations(self):
        return self.repo.list_violations()

    def list_violations_page(self, limit: int, offset: int):
        if hasattr(self.repo, "list_violations_page") and hasattr(self.repo, "count_violations"):
            return self.repo.list_violations_page(limit=limit, offset=offset), self.repo.count_violations()
        items = self.repo.list_violations()
        return items[offset : offset + limit], len(items)

    def _sign_in_before_minutes(self) -> int:
        return read_int_parameter(self.repo, "sign_in_before_minutes", self.sign_in_before_minutes)

    def _auto_cancel_minutes(self) -> int:
        return read_int_parameter(self.repo, "auto_cancel_minutes", self.auto_cancel_minutes)


__all__ = ["SignInService"]
