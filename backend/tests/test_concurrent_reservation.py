"""并发预约测试"""
import concurrent.futures
from datetime import datetime, time

import pytest

from app.core.config import Settings
from app.core.container import build_container
from app.modules.reservation.service import ReservationError


def test_concurrent_reservation_conflict():
    """测试并发预约同一座位只能成功一个"""
    settings = Settings(repository_mode="sqlalchemy", database_url="sqlite:///:memory:")
    container = build_container(settings.repository_mode, settings.database_url, auto_seed_demo_data=True)
    service = container.reservation_service

    # 准备测试数据
    start_at = datetime(2026, 5, 1, 18, 0)
    end_at = datetime(2026, 5, 1, 20, 0)
    seat_id = 101
    student_ids = [1, 2]  # 两个学生同时预约

    def try_reserve(student_id: int) -> tuple[bool, str]:
        try:
            service.create_reservation(student_id, seat_id, start_at, end_at)
            return True, "success"
        except ReservationError as e:
            return False, e.message

    # 并发执行预约
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(try_reserve, sid) for sid in student_ids]
        results = [f.result() for f in futures]

    # 验证只有一个成功
    success_count = sum(1 for success, _ in results if success)
    assert success_count == 1, f"应该只有1个预约成功，实际成功了 {success_count} 个"

    # 验证失败的是因为冲突
    failed_messages = [msg for success, msg in results if not success]
    assert any("已被预约" in msg or "conflict" in msg for msg in failed_messages)


def test_concurrent_reservation_different_seats():
    """测试并发预约不同座位都能成功"""
    settings = Settings(repository_mode="sqlalchemy", database_url="sqlite:///:memory:")
    container = build_container(settings.repository_mode, settings.database_url, auto_seed_demo_data=True)
    service = container.reservation_service

    start_at = datetime(2026, 5, 1, 18, 0)
    end_at = datetime(2026, 5, 1, 20, 0)

    def try_reserve(student_id: int, seat_id: int) -> bool:
        try:
            service.create_reservation(student_id, seat_id, start_at, end_at)
            return True
        except ReservationError:
            return False

    # 并发预约不同座位
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(try_reserve, 1, 101),
            executor.submit(try_reserve, 2, 102),
        ]
        results = [f.result() for f in futures]

    # 验证都成功
    assert all(results), "不同座位的并发预约应该都成功"


def test_database_unique_constraint_prevents_duplicate_slots():
    """测试数据库唯一约束防止重复 slot"""
    settings = Settings(repository_mode="sqlalchemy", database_url="sqlite:///:memory:")
    container = build_container(settings.repository_mode, settings.database_url, auto_seed_demo_data=True)
    repo = container.repo

    from app.domain import Reservation, ReservationSlot

    start_at = datetime(2026, 5, 1, 18, 0)
    end_at = datetime(2026, 5, 1, 19, 0)

    # 创建第一个预约
    reservation1 = Reservation(
        id=0,
        student_id=1,
        seat_id=101,
        room_id=10,
        start_at=start_at,
        end_at=end_at,
    )
    slots1 = [ReservationSlot(reservation_id=0, seat_id=101, slot_start=start_at, slot_end=end_at)]
    repo.create_reservation(reservation1, slots1)

    # 尝试创建冲突的预约
    reservation2 = Reservation(
        id=0,
        student_id=2,
        seat_id=101,
        room_id=10,
        start_at=start_at,
        end_at=end_at,
    )
    slots2 = [ReservationSlot(reservation_id=0, seat_id=101, slot_start=start_at, slot_end=end_at)]

    with pytest.raises(ValueError, match="slot_conflict"):
        repo.create_reservation(reservation2, slots2)
