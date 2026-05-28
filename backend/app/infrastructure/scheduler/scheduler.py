from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from app.modules.notification.service import NotificationService
from app.modules.signin.service import SignInService


def create_background_scheduler(
    notification_service: NotificationService,
    sign_in_service: SignInService,
    now_provider: Callable[[], datetime] | None = None,
) -> BackgroundScheduler:
    now = now_provider or datetime.now
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")

    scheduler.add_job(
        lambda: notification_service.generate_due_notifications(now()),
        trigger="interval",
        minutes=1,
        id="generate-reminders",
        replace_existing=True,
    )
    scheduler.add_job(
        lambda: sign_in_service.auto_cancel_no_show(now()),
        trigger="interval",
        minutes=1,
        id="auto-cancel-no-show",
        replace_existing=True,
    )

    return scheduler
