from __future__ import annotations

from datetime import date, datetime, timedelta
import secrets

from loguru import logger

from app.core.business_metrics import (
    record_reservation_cancelled,
    record_sign_in_failed,
    record_sign_in_success,
    record_violation_recorded,
)
from app.core.exceptions import AppError
from app.domain import Reservation, RoomSignCode, ViolationRecord
from app.domain.ports import SignInRepository


class SignInService:
    def __init__(
        self,
        repo: SignInRepository,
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
            raise AppError("自习室不存在", 404)
        code = f"{secrets.randbelow(900000) + 100000}"
        return self.repo.create_or_update_sign_code(room_id, sign_date, code)

    def sign_in(self, student_id: int, reservation_id: int, code: str, now: datetime | None = None) -> Reservation:
        current_time = now or self.now_provider()
        reservation = self.repo.get_reservation(reservation_id)
        if reservation is None:
            raise AppError("预约不存在", 404)
        if reservation.student_id != student_id:
            raise AppError("不能签到其他学生的预约", 403)
        if reservation.status != "PENDING_SIGN_IN":
            raise AppError("当前预约状态不可签到")

        earliest = reservation.start_at - timedelta(minutes=self.sign_in_before_minutes)
        latest = reservation.start_at + timedelta(minutes=self.auto_cancel_minutes)
        if current_time < earliest or current_time > latest:
            raise AppError("当前不在签到时间窗口内")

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
            record_sign_in_failed("invalid_code")
            raise AppError("签到编码错误")

        updated = self.repo.update_reservation_status(reservation_id, "SIGNED_IN")
        if updated is None:
            raise AppError("预约不存在", 404)
        logger.info(
            "签到成功",
            extra={
                "event": "sign_in",
                "student_id": student_id,
                "reservation_id": reservation_id,
                "room_id": reservation.room_id,
            },
        )
        record_sign_in_success()
        return updated

    def auto_cancel_no_show(self, now: datetime | None = None) -> list[Reservation]:
        current_time = now or self.now_provider()
        cancelled: list[Reservation] = []
        for reservation in self.repo.list_pending_reservations():
            if current_time <= reservation.start_at + timedelta(minutes=self.auto_cancel_minutes):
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
            record_reservation_cancelled("no_show")
            record_violation_recorded("NO_SHOW")
            cancelled.append(updated)
        return cancelled

    def list_violations(self):
        return self.repo.list_violations()


__all__ = ["SignInService"]
