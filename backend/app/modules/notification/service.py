from __future__ import annotations

from datetime import datetime, timedelta

from app.core.parameters import read_int_parameter
from app.domain import NotificationRecord
from app.infrastructure.persistence.inmemory import InMemoryRepository


class NotificationService:
    def __init__(
        self,
        repo: InMemoryRepository,
        remind_before_minutes: int = 15,
        late_remind_minutes: int = 10,
        now_provider=None,
    ) -> None:
        self.repo = repo
        self.remind_before_minutes = remind_before_minutes
        self.late_remind_minutes = late_remind_minutes
        self.now_provider = now_provider or datetime.now

    def generate_due_notifications(self, now: datetime | None = None) -> list[NotificationRecord]:
        current_time = now or self.now_provider()
        remind_before_minutes = self._remind_before_minutes()
        late_remind_minutes = self._late_remind_minutes()
        created: list[NotificationRecord] = []
        for reservation in self.repo.list_pending_reservations():
            before_time = reservation.start_at - timedelta(minutes=remind_before_minutes)
            late_time = reservation.start_at + timedelta(minutes=late_remind_minutes)
            if current_time >= before_time and not self.repo.has_notification(reservation.id, "BEFORE_REMIND"):
                created.append(
                    self.repo.create_notification(
                        NotificationRecord(
                            id=0,
                            receiver_id=reservation.student_id,
                            reservation_id=reservation.id,
                            type="BEFORE_REMIND",
                            title="预约即将开始",
                            content="你的自习座位预约即将开始，请按时前往。",
                            status="SENT",
                            created_at=current_time,
                        )
                    )
                )
            if current_time >= late_time and not self.repo.has_notification(reservation.id, "LATE_REMIND"):
                created.append(
                    self.repo.create_notification(
                        NotificationRecord(
                            id=0,
                            receiver_id=reservation.student_id,
                            reservation_id=reservation.id,
                            type="LATE_REMIND",
                            title="预约尚未签到",
                            content="你的自习座位预约已开始，请尽快签到。",
                            status="SENT",
                            created_at=current_time,
                        )
                    )
                )
        return created

    def list_notifications(self, receiver_id: int) -> list[NotificationRecord]:
        return self.repo.list_notifications_by_receiver(receiver_id)

    def list_all_notifications(
        self,
        receiver_id: int | None = None,
        notification_type: str | None = None,
    ) -> list[NotificationRecord]:
        return self.repo.list_all_notifications(receiver_id=receiver_id, notification_type=notification_type)

    def _remind_before_minutes(self) -> int:
        return read_int_parameter(self.repo, "remind_before_minutes", self.remind_before_minutes)

    def _late_remind_minutes(self) -> int:
        return read_int_parameter(self.repo, "late_remind_minutes", self.late_remind_minutes)


__all__ = ["NotificationService"]
