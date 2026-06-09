from datetime import datetime

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.seed import seed_repository
from app.infrastructure.scheduler.scheduler import create_background_scheduler
from app.modules.notification.service import NotificationService
from app.modules.signin.service import SignInService


def test_scheduler_registers_reminder_and_auto_cancel_jobs() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    scheduler = create_background_scheduler(
        notification_service=NotificationService(repo),
        sign_in_service=SignInService(repo),
        now_provider=lambda: datetime(2099, 5, 1, 18, 16),
    )

    job_ids = {job.id for job in scheduler.get_jobs()}

    assert {"generate-reminders", "auto-cancel-no-show"} <= job_ids
