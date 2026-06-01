from datetime import datetime, timedelta

from app.infrastructure.persistence.inmemory import InMemoryRepository, seed_repository
from app.modules.notification.service import NotificationService
from app.modules.reservation.service import ReservationService


def make_services() -> tuple[ReservationService, NotificationService]:
    repo = InMemoryRepository()
    seed_repository(repo)
    return ReservationService(repo), NotificationService(repo)


def test_generate_before_and_late_notifications_once() -> None:
    reservation_service, notification_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    before = notification_service.generate_due_notifications(
        now=reservation.start_at - timedelta(minutes=15)
    )
    duplicate_before = notification_service.generate_due_notifications(
        now=reservation.start_at - timedelta(minutes=15)
    )
    late = notification_service.generate_due_notifications(
        now=reservation.start_at + timedelta(minutes=10)
    )

    assert [item.type for item in before] == ["BEFORE_REMIND"]
    assert duplicate_before == []
    assert [item.type for item in late] == ["LATE_REMIND"]


def test_student_can_list_own_notifications() -> None:
    reservation_service, notification_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    notification_service.generate_due_notifications(now=reservation.start_at - timedelta(minutes=15))

    notifications = notification_service.list_notifications(receiver_id=1)

    assert len(notifications) == 1
    assert notifications[0].receiver_id == 1


def test_notifications_use_runtime_reminder_parameters() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("remind_before_minutes", "30")
    reservation_service = ReservationService(repo)
    notification_service = NotificationService(repo)
    reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    notifications = notification_service.generate_due_notifications(now=datetime(2026, 6, 2, 17, 31))

    assert [notification.type for notification in notifications] == ["BEFORE_REMIND"]


def test_admin_can_list_all_notifications_with_filters() -> None:
    reservation_service, notification_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )
    notification_service.generate_due_notifications(now=reservation.start_at - timedelta(minutes=15))
    notification_service.generate_due_notifications(now=reservation.start_at + timedelta(minutes=10))

    all_notifications = notification_service.list_all_notifications()
    late_notifications = notification_service.list_all_notifications(notification_type="LATE_REMIND")
    receiver_notifications = notification_service.list_all_notifications(receiver_id=1)

    assert len(all_notifications) == 2
    assert len(late_notifications) == 1
    assert late_notifications[0].type == "LATE_REMIND"
    assert len(receiver_notifications) == 2
