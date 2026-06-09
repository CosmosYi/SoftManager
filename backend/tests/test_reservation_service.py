from datetime import datetime

import pytest

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.seed import seed_repository
from app.core.exceptions import AppError
from app.modules.reservation.service import ReservationService


def make_service(now: datetime | None = None) -> ReservationService:
    repo = InMemoryRepository()
    seed_repository(repo)
    if now is None:
        return ReservationService(repo)
    return ReservationService(repo, now_provider=lambda: now)


def test_search_available_seats_filters_by_power_and_time() -> None:
    service = make_service()

    seats = service.search_available_seats(
        student_id=1,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
        near_power=True,
        near_window=False,
    )

    assert seats
    assert seats[0].seat_no == "A-01"
    assert all(seat.near_power is True and seat.near_window is False for seat in seats)


def test_create_reservation_rejects_duration_over_four_hours() -> None:
    service = make_service()

    with pytest.raises(AppError, match="单次预约不能超过 4 小时"):
        service.create_reservation(
            student_id=1,
            seat_id=101,
            start_at=datetime(2099, 5, 1, 8, 0),
            end_at=datetime(2099, 5, 1, 13, 0),
        )


def test_create_reservation_rejects_past_time_range() -> None:
    service = make_service(now=datetime(2099, 5, 1, 18, 0))

    with pytest.raises(AppError, match="不能预约已经开始或过去的时间段"):
        service.create_reservation(
            student_id=1,
            seat_id=101,
            start_at=datetime(2099, 5, 1, 17, 30),
            end_at=datetime(2099, 5, 1, 20, 0),
        )


def test_create_reservation_rejects_conflicting_seat_slot() -> None:
    service = make_service()

    first = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )

    assert first.status == "PENDING_SIGN_IN"

    with pytest.raises(AppError, match="该座位在所选时间段已被预约"):
        service.create_reservation(
            student_id=2,
            seat_id=101,
            start_at=datetime(2099, 5, 1, 19, 0),
            end_at=datetime(2099, 5, 1, 21, 0),
        )


def test_create_reservation_rejects_overlapping_non_aligned_time_range() -> None:
    service = make_service()

    service.create_reservation(
        student_id=1,
        seat_id=102,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )

    with pytest.raises(AppError, match="该座位在所选时间段已被预约"):
        service.create_reservation(
            student_id=2,
            seat_id=102,
            start_at=datetime(2099, 5, 1, 19, 30),
            end_at=datetime(2099, 5, 1, 20, 30),
        )


def test_department_room_only_allows_same_department_student() -> None:
    service = make_service()

    with pytest.raises(AppError, match="该自习室仅对所属院系开放"):
        service.create_reservation(
            student_id=4,
            seat_id=301,
            start_at=datetime(2099, 5, 1, 18, 0),
            end_at=datetime(2099, 5, 1, 20, 0),
        )
