"""Redis 缓存客户端"""
from __future__ import annotations

import json
from typing import Any

import redis
from loguru import logger
from redis.exceptions import RedisError


class CacheClient:
    """Redis 缓存客户端"""

    def __init__(self, redis_url: str | None = None):
        """
        初始化 Redis 客户端

        Args:
            redis_url: Redis 连接 URL，格式: redis://host:port/db
        """
        if redis_url:
            try:
                client = redis.from_url(redis_url, decode_responses=True)
                client.ping()
                self.client = client
                self.enabled = True
                logger.info(f"Redis 缓存已启用: {redis_url}")
            except RedisError as exc:
                self.client = None
                self.enabled = False
                logger.warning(f"Redis 不可用，缓存自动禁用: {exc}")
        else:
            self.client = None
            self.enabled = False
            logger.warning("Redis URL 未配置，缓存功能禁用")

    def get(self, key: str) -> Any | None:
        """获取缓存"""
        if not self.enabled:
            return None

        try:
            value = self.client.get(key)
            if value:
                logger.debug(f"缓存命中: {key}")
                return json.loads(value)
            logger.debug(f"缓存未命中: {key}")
            return None
        except Exception as e:
            logger.error(f"缓存读取失败: {key}, 错误: {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """
        设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒），默认 5 分钟

        Returns:
            是否设置成功
        """
        if not self.enabled:
            return False

        try:
            import random
            # 添加随机偏移，避免缓存雪崩
            actual_ttl = ttl + random.randint(0, int(ttl * 0.1))
            serialized = json.dumps(value, default=str)
            self.client.setex(key, actual_ttl, serialized)
            logger.debug(f"缓存设置成功: {key}, TTL={actual_ttl}s")
            return True
        except Exception as e:
            logger.error(f"缓存设置失败: {key}, 错误: {e}")
            return False

    def delete(self, key: str) -> bool:
        """删除缓存"""
        if not self.enabled:
            return False

        try:
            self.client.delete(key)
            logger.debug(f"缓存删除: {key}")
            return True
        except Exception as e:
            logger.error(f"缓存删除失败: {key}, 错误: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """
        批量删除匹配模式的缓存

        Args:
            pattern: 匹配模式，如 "room:*"

        Returns:
            删除的键数量
        """
        if not self.enabled:
            return 0

        try:
            keys = self.client.keys(pattern)
            if keys:
                count = self.client.delete(*keys)
                logger.info(f"批量删除缓存: {pattern}, 数量={count}")
                return count
            return 0
        except Exception as e:
            logger.error(f"批量删除缓存失败: {pattern}, 错误: {e}")
            return 0

    def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        if not self.enabled:
            return False

        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"缓存检查失败: {key}, 错误: {e}")
            return False

    def incr(self, key: str, amount: int = 1) -> int | None:
        """
        原子递增

        Args:
            key: 缓存键
            amount: 递增量

        Returns:
            递增后的值
        """
        if not self.enabled:
            return None

        try:
            return self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"缓存递增失败: {key}, 错误: {e}")
            return None

    def get_stats(self) -> dict[str, Any]:
        """获取缓存统计信息"""
        if not self.enabled:
            return {"enabled": False}

        try:
            info = self.client.info("stats")
            return {
                "enabled": True,
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0),
                "hit_rate": self._calculate_hit_rate(info),
            }
        except Exception as e:
            logger.error(f"获取缓存统计失败: {e}")
            return {"enabled": True, "error": str(e)}

    def _calculate_hit_rate(self, info: dict) -> float:
        """计算缓存命中率"""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        return round(hits / total * 100, 2) if total > 0 else 0.0


# 缓存键生成器
class CacheKeys:
    """缓存键命名规范"""

    @staticmethod
    def room(room_id: int) -> str:
        return f"room:{room_id}"

    @staticmethod
    def rooms_list() -> str:
        return "rooms:list"

    @staticmethod
    def seat(seat_id: int) -> str:
        return f"seat:{seat_id}"

    @staticmethod
    def seats_by_room(room_id: int) -> str:
        return f"seats:room:{room_id}"

    @staticmethod
    def available_seats(date: str, start_time: str, end_time: str) -> str:
        return f"seats:available:{date}:{start_time}:{end_time}"

    @staticmethod
    def user_permissions(user_id: int) -> str:
        return f"user:{user_id}:permissions"

    @staticmethod
    def system_parameters() -> str:
        return "system:parameters"
