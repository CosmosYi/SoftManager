"""缓存测试"""
from datetime import time

import pytest

from app.infrastructure.cache.client import CacheClient, CacheKeys
from app.infrastructure.persistence.seed import seed_sqlalchemy_repository
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.modules.admin.service import AdminService


def test_cache_disabled_when_no_redis_url():
    """无 Redis URL 时缓存禁用"""
    cache = CacheClient(None)
    assert not cache.enabled
    assert cache.get("test") is None
    assert not cache.set("test", "value")


def test_cache_set_and_get():
    """测试缓存设置和获取"""
    cache = CacheClient("redis://localhost:6379/15")
    if not cache.enabled:
        pytest.skip("Redis 未启动")

    # 设置缓存
    assert cache.set("test:key", {"data": "value"}, ttl=60)

    # 获取缓存
    result = cache.get("test:key")
    assert result == {"data": "value"}

    # 清理
    cache.delete("test:key")


def test_cache_delete():
    """测试缓存删除"""
    cache = CacheClient("redis://localhost:6379/15")
    if not cache.enabled:
        pytest.skip("Redis 未启动")

    cache.set("test:delete", "value")
    assert cache.exists("test:delete")

    cache.delete("test:delete")
    assert not cache.exists("test:delete")


def test_cache_delete_pattern():
    """测试批量删除"""
    cache = CacheClient("redis://localhost:6379/15")
    if not cache.enabled:
        pytest.skip("Redis 未启动")

    # 设置多个缓存
    cache.set("test:pattern:1", "value1")
    cache.set("test:pattern:2", "value2")
    cache.set("test:other", "value3")

    # 批量删除
    count = cache.delete_pattern("test:pattern:*")
    assert count == 2

    # 验证
    assert not cache.exists("test:pattern:1")
    assert not cache.exists("test:pattern:2")
    assert cache.exists("test:other")

    # 清理
    cache.delete("test:other")


def test_cache_keys():
    """测试缓存键生成"""
    assert CacheKeys.room(10) == "room:10"
    assert CacheKeys.rooms_list() == "rooms:list"
    assert CacheKeys.seat(101) == "seat:101"
    assert CacheKeys.user_permissions(1) == "user:1:permissions"
    assert CacheKeys.available_seats("2099-05-01", "18:00", "20:00") == "seats:available:2099-05-01:18:00:20:00"


class FakeCache:
    def __init__(self) -> None:
        self.deleted: list[str] = []
        self.deleted_patterns: list[str] = []

    def get(self, key: str):
        return None

    def set(self, key: str, value, ttl: int = 300) -> bool:
        return True

    def delete(self, key: str) -> bool:
        self.deleted.append(key)
        return True

    def delete_pattern(self, pattern: str) -> int:
        self.deleted_patterns.append(pattern)
        return 1


def test_admin_service_invalidates_cache_after_room_related_updates(tmp_path) -> None:
    repo = create_sqlalchemy_repository(f"sqlite:///{tmp_path / 'cache-room.db'}")
    seed_sqlalchemy_repository(repo)
    cache = FakeCache()
    service = AdminService(repo, cache=cache)

    service.update_room(
        room_id=10,
        name="第一自习室",
        campus="主校区",
        building="图书馆",
        room_no="301",
        open_scope="ALL",
        status="ENABLED",
    )
    service.update_room_status(10, "DISABLED")
    service.update_opening_rule(10, open_start=time(8, 0), open_end=time(21, 0), status="ENABLED")

    assert cache.deleted.count(CacheKeys.rooms_list()) >= 3
    assert cache.deleted_patterns.count("seats:available:*") >= 3


def test_admin_service_invalidates_cache_after_seat_updates(tmp_path) -> None:
    repo = create_sqlalchemy_repository(f"sqlite:///{tmp_path / 'cache-seat.db'}")
    seed_sqlalchemy_repository(repo)
    cache = FakeCache()
    service = AdminService(repo, cache=cache)

    service.update_seat(101, room_id=10, seat_no="A-01", near_power=True, near_window=False, status="ENABLED")
    service.update_seat_status(101, "DISABLED")

    assert cache.deleted.count(CacheKeys.rooms_list()) == 0
    assert cache.deleted_patterns.count("seats:available:*") >= 2
