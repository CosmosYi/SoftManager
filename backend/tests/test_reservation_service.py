from datetime import datetime

import pytest

from app.infrastructure.persistence.inmemory import InMemoryRepository, seed_repository
from app.modules.reservation.service import ReservationError, ReservationService


def make_service(now: datetime | None = None) -> ReservationService:
    repo = InMemoryRepository()
    seed_repository(repo)
    current_time = now or datetime(2026, 6, 2, 7, 0)
    return ReservationService(repo, now_provider=lambda: current_time)


def test_search_available_seats_filters_by_power_and_time() -> None:
    service = make_service()

    seats = service.search_available_seats(
        student_id=1,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
        near_power=True,
        near_window=False,
    )

    assert [seat.seat_no for seat in seats] == ["A-01"]


def test_search_available_seats_filters_by_campus_and_room() -> None:
    service = make_service()

    seats = service.search_available_seats(
        student_id=1,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
        campus="主校区",
        room_id=20,
    )

    assert [seat.seat_no for seat in seats] == ["S-01"]


def test_create_reservation_rejects_duration_over_four_hours() -> None:
    service = make_service()

    with pytest.raises(ReservationError, match="单次预约不能超过 4 小时"):
        service.create_reservation(
            student_id=1,
            seat_id=101,
            start_at=datetime(2026, 6, 2, 8, 0),
            end_at=datetime(2026, 6, 2, 13, 0),
        )


def test_create_reservation_uses_runtime_max_hours_parameter() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("max_reservation_hours", "6")
    service = ReservationService(repo, now_provider=lambda: datetime(2026, 6, 2, 7, 0))

    reservation = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 8, 0),
        end_at=datetime(2026, 6, 2, 13, 0),
    )

    assert reservation.status == "PENDING_SIGN_IN"


def test_create_reservation_rejects_past_time_range() -> None:
    service = make_service(now=datetime(2026, 6, 2, 18, 0))

    with pytest.raises(ReservationError, match="不能预约已经开始或过去的时间段"):
        service.create_reservation(
            student_id=1,
            seat_id=101,
            start_at=datetime(2026, 6, 2, 17, 30),
            end_at=datetime(2026, 6, 2, 20, 0),
        )


def test_create_reservation_allows_next_day() -> None:
    service = make_service(now=datetime(2026, 6, 2, 12, 0))

    reservation = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 3, 18, 0),
        end_at=datetime(2026, 6, 3, 20, 0),
    )

    assert reservation.status == "PENDING_SIGN_IN"


def test_create_reservation_rejects_more_than_one_day_in_advance() -> None:
    service = make_service(now=datetime(2026, 6, 2, 12, 0))

    with pytest.raises(ReservationError, match="最多只能提前一天预约"):
        service.create_reservation(
            student_id=1,
            seat_id=101,
            start_at=datetime(2026, 6, 4, 18, 0),
            end_at=datetime(2026, 6, 4, 20, 0),
        )


def test_search_available_seats_rejects_more_than_one_day_in_advance() -> None:
    service = make_service(now=datetime(2026, 6, 2, 12, 0))

    with pytest.raises(ReservationError, match="最多只能提前一天预约"):
        service.search_available_seats(
            student_id=1,
            start_at=datetime(2026, 6, 4, 18, 0),
            end_at=datetime(2026, 6, 4, 20, 0),
        )


def test_create_reservation_rejects_conflicting_seat_slot() -> None:
    service = make_service()

    first = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    assert first.status == "PENDING_SIGN_IN"

    with pytest.raises(ReservationError, match="该座位在所选时间段已被预约"):
        service.create_reservation(
            student_id=2,
            seat_id=101,
            start_at=datetime(2026, 6, 2, 19, 0),
            end_at=datetime(2026, 6, 2, 21, 0),
        )


def test_create_reservation_rejects_overlapping_non_aligned_time_range() -> None:
    service = make_service()

    service.create_reservation(
        student_id=1,
        seat_id=102,
        start_at=datetime(2026, 6, 2, 18, 0),
        end_at=datetime(2026, 6, 2, 20, 0),
    )

    with pytest.raises(ReservationError, match="该座位在所选时间段已被预约"):
        service.create_reservation(
            student_id=2,
            seat_id=102,
            start_at=datetime(2026, 6, 2, 19, 30),
            end_at=datetime(2026, 6, 2, 20, 30),
        )


def test_department_room_only_allows_same_department_student() -> None:
    service = make_service()

    with pytest.raises(ReservationError, match="该自习室仅对所属院系开放"):
        service.create_reservation(
            student_id=2,
            seat_id=201,
            start_at=datetime(2026, 6, 2, 18, 0),
            end_at=datetime(2026, 6, 2, 20, 0),
        )
