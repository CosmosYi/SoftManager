"""Redis 分布式锁实现"""
from __future__ import annotations

import time
import uuid
from contextlib import contextmanager
from typing import Generator

from loguru import logger
from redis import Redis
from redis.exceptions import RedisError


class DistributedLock:
    """Redis 分布式锁"""

    def __init__(self, redis_client: Redis | None, key_prefix: str = "lock:"):
        """
        初始化分布式锁

        Args:
            redis_client: Redis 客户端
            key_prefix: 锁键前缀
        """
        self.redis = redis_client
        self.key_prefix = key_prefix
        self.enabled = redis_client is not None

    def _get_lock_key(self, resource: str) -> str:
        """生成锁键"""
        return f"{self.key_prefix}{resource}"

    @contextmanager
    def acquire(
        self,
        resource: str,
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: int = 5,
    ) -> Generator[bool, None, None]:
        """
        获取分布式锁（上下文管理器）

        Args:
            resource: 资源标识
            timeout: 锁超时时间（秒），防止死锁
            blocking: 是否阻塞等待
            blocking_timeout: 阻塞等待超时时间（秒）

        Yields:
            是否成功获取锁

        Example:
            with lock.acquire("reservation:seat:123") as acquired:
                if acquired:
                    # 执行需要加锁的操作
                    pass
        """
        if not self.enabled:
            # Redis 不可用时降级为无锁模式
            logger.warning(f"分布式锁未启用，跳过加锁: {resource}")
            yield True
            return

        lock_key = self._get_lock_key(resource)
        lock_value = str(uuid.uuid4())
        acquired = False

        try:
            # 尝试获取锁
            if blocking:
                acquired = self._acquire_blocking(lock_key, lock_value, timeout, blocking_timeout)
            else:
                acquired = self._acquire_non_blocking(lock_key, lock_value, timeout)

            if acquired:
                logger.debug(f"获取分布式锁成功: {resource}")
            else:
                logger.warning(f"获取分布式锁失败: {resource}")

            yield acquired

        finally:
            # 释放锁
            if acquired:
                self._release(lock_key, lock_value)
                logger.debug(f"释放分布式锁: {resource}")

    def _acquire_non_blocking(self, lock_key: str, lock_value: str, timeout: int) -> bool:
        """非阻塞获取锁"""
        try:
            # SET key value NX EX timeout
            return bool(self.redis.set(lock_key, lock_value, nx=True, ex=timeout))
        except RedisError as e:
            logger.error(f"获取锁失败: {lock_key}, 错误: {e}")
            return False

    def _acquire_blocking(self, lock_key: str, lock_value: str, timeout: int, blocking_timeout: int) -> bool:
        """阻塞获取锁"""
        start_time = time.time()
        while True:
            # 尝试获取锁
            if self._acquire_non_blocking(lock_key, lock_value, timeout):
                return True

            # 检查是否超时
            if time.time() - start_time >= blocking_timeout:
                return False

            # 短暂休眠后重试
            time.sleep(0.1)

    def _release(self, lock_key: str, lock_value: str) -> bool:
        """
        释放锁（使用 Lua 脚本保证原子性）

        只有持有锁的客户端才能释放锁
        """
        try:
            # Lua 脚本：检查值是否匹配，匹配则删除
            lua_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            result = self.redis.eval(lua_script, 1, lock_key, lock_value)
            return bool(result)
        except RedisError as e:
            logger.error(f"释放锁失败: {lock_key}, 错误: {e}")
            return False


class LockKeys:
    """锁键命名规范"""

    @staticmethod
    def reservation_create(seat_id: int, date: str, start_time: str) -> str:
        """预约创建锁"""
        return f"reservation:create:{seat_id}:{date}:{start_time}"

    @staticmethod
    def seat_operation(seat_id: int) -> str:
        """座位操作锁"""
        return f"seat:operation:{seat_id}"

    @staticmethod
    def user_operation(user_id: int) -> str:
        """用户操作锁"""
        return f"user:operation:{user_id}"

    @staticmethod
    def room_operation(room_id: int) -> str:
        """自习室操作锁"""
        return f"room:operation:{room_id}"
