"""分布式锁集成测试"""
import time
from datetime import datetime, timedelta

import pytest

from app.infrastructure.lock.distributed import DistributedLock, LockKeys


def test_distributed_lock_basic(redis_client):
    """测试基本的锁获取和释放"""
    lock = DistributedLock(redis_client)
    resource = "test:resource:1"

    with lock.acquire(resource, timeout=5) as acquired:
        assert acquired is True
        # 验证锁已被持有
        assert redis_client.exists(f"lock:{resource}") == 1


def test_distributed_lock_conflict(redis_client):
    """测试锁冲突场景"""
    lock = DistributedLock(redis_client)
    resource = "test:resource:2"

    # 第一个客户端获取锁
    with lock.acquire(resource, timeout=5, blocking=False) as acquired1:
        assert acquired1 is True

        # 第二个客户端尝试获取同一个锁（非阻塞）
        with lock.acquire(resource, timeout=5, blocking=False) as acquired2:
            assert acquired2 is False


def test_distributed_lock_blocking(redis_client):
    """测试阻塞等待锁"""
    lock = DistributedLock(redis_client)
    resource = "test:resource:3"

    # 第一个客户端获取锁并短暂持有
    with lock.acquire(resource, timeout=2, blocking=False) as acquired1:
        assert acquired1 is True

        # 启动线程在 1 秒后释放锁
        import threading

        def release_after_delay():
            time.sleep(1)

        threading.Thread(target=release_after_delay).start()

    # 第二个客户端阻塞等待（锁已释放）
    with lock.acquire(resource, timeout=5, blocking=True, blocking_timeout=3) as acquired2:
        assert acquired2 is True


def test_distributed_lock_timeout(redis_client):
    """测试锁自动超时"""
    lock = DistributedLock(redis_client)
    resource = "test:resource:4"

    # 获取锁，设置 1 秒超时
    with lock.acquire(resource, timeout=1, blocking=False) as acquired:
        assert acquired is True

    # 等待锁超时
    time.sleep(1.5)

    # 验证锁已自动释放
    assert redis_client.exists(f"lock:{resource}") == 0


def test_distributed_lock_disabled():
    """测试 Redis 不可用时的降级行为"""
    lock = DistributedLock(None)
    resource = "test:resource:5"

    # 无 Redis 时应该直接返回成功
    with lock.acquire(resource) as acquired:
        assert acquired is True


def test_lock_keys_naming():
    """测试锁键命名规范"""
    assert LockKeys.reservation_create(123, "2026-04-15", "09:00") == "reservation:create:123:2026-04-15:09:00"
    assert LockKeys.seat_operation(456) == "seat:operation:456"
    assert LockKeys.user_operation(789) == "user:operation:789"
    assert LockKeys.room_operation(101) == "room:operation:101"


@pytest.fixture
def redis_client():
    """Redis 测试客户端"""
    import redis

    client = redis.from_url("redis://localhost:6379/15", decode_responses=True)
    try:
        client.ping()
        yield client
        # 清理测试数据
        client.flushdb()
    except redis.ConnectionError:
        pytest.skip("Redis 不可用")
