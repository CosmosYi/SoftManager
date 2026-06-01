from datetime import date, datetime, timedelta

import pytest

from app.infrastructure.persistence.inmemory import InMemoryRepository, seed_repository
from app.modules.reservation.service import ReservationError, ReservationService
from app.modules.signin.service import SignInService


def make_services() -> tuple[ReservationService, SignInService]:
    repo = InMemoryRepository()
    seed_repository(repo)
    return ReservationService(repo), SignInService(repo)


def test_student_can_sign_in_with_room_code() -> None:
    reservation_service, sign_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )
    code = sign_service.generate_room_code(room_id=10, sign_date=date(2026, 6, 2))

    signed = sign_service.sign_in(
        student_id=1,
        reservation_id=reservation.id,
        code=code.code,
        now=datetime(2026, 6, 2, 17, 50),
    )

    assert signed.status == "SIGNED_IN"


def test_sign_in_rejects_wrong_code() -> None:
    reservation_service, sign_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )
    sign_service.generate_room_code(room_id=10, sign_date=date(2026, 6, 2))

    with pytest.raises(ReservationError, match="签到编码错误"):
        sign_service.sign_in(
            student_id=1,
            reservation_id=reservation.id,
            code="000000",
            now=datetime(2026, 6, 2, 17, 50),
        )


def test_auto_cancel_creates_violation_after_grace_period() -> None:
    reservation_service, sign_service = make_services()
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    cancelled = sign_service.auto_cancel_no_show(now=reservation.start_at + timedelta(minutes=16))
    violations = sign_service.list_violations()

    assert [item.id for item in cancelled] == [reservation.id]
    assert violations[0].student_id == 1
    assert violations[0].reservation_id == reservation.id


def test_sign_in_uses_runtime_auto_cancel_parameter() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("auto_cancel_minutes", "30")
    reservation_service = ReservationService(repo)
    sign_service = SignInService(repo)
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )
    code = sign_service.generate_room_code(room_id=10, sign_date=date(2026, 6, 2))

    signed = sign_service.sign_in(
        student_id=1,
        reservation_id=reservation.id,
        code=code.code,
        now=datetime(2026, 6, 2, 18, 20),
    )

    assert signed.status == "SIGNED_IN"


def test_sign_in_uses_now_provider_when_request_does_not_pass_now() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    reservation_service = ReservationService(repo)
    sign_service = SignInService(repo, now_provider=lambda: datetime(2026, 6, 2, 17, 50))

    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )
    code = sign_service.generate_room_code(room_id=10, sign_date=date(2026, 6, 2))

    signed = sign_service.sign_in(
        student_id=1,
        reservation_id=reservation.id,
        code=code.code,
    )

    assert signed.status == "SIGNED_IN"
