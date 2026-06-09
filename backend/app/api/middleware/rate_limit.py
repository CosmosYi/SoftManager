"""API 限流中间件"""
from __future__ import annotations

import time
from collections import defaultdict
from hashlib import sha256
from threading import Lock

from fastapi import Request, status
from fastapi.responses import JSONResponse
from loguru import logger


class RateLimiter:
    """简单的内存限流器"""

    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests: dict[str, list[float]] = defaultdict(list)
        self.lock = Lock()

    def is_allowed(self, key: str) -> bool:
        """检查是否允许请求"""
        now = time.time()
        minute_ago = now - 60

        with self.lock:
            # 清理过期记录
            self.requests[key] = [t for t in self.requests[key] if t > minute_ago]

            # 检查限流
            if len(self.requests[key]) >= self.requests_per_minute:
                return False

            # 记录请求
            self.requests[key].append(now)
            return True

    def get_remaining(self, key: str) -> int:
        """获取剩余请求数"""
        now = time.time()
        minute_ago = now - 60

        with self.lock:
            recent = [t for t in self.requests[key] if t > minute_ago]
            return max(0, self.requests_per_minute - len(recent))


# 全局限流器实例
_rate_limiter = RateLimiter(requests_per_minute=100)


def reset_rate_limiter() -> None:
    with _rate_limiter.lock:
        _rate_limiter.requests.clear()


async def rate_limit_middleware(request: Request, call_next):
    """限流中间件"""
    # 获取客户端标识（IP 或用户 ID）
    client_ip = request.client.host if request.client else "unknown"
    user_id = None

    # 尝试从 token 获取用户 ID
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
        user_id = sha256(token.encode("utf-8")).hexdigest()

    # 使用用户 ID 或 IP 作为限流键
    rate_limit_key = f"user:{user_id}" if user_id else f"ip:{client_ip}"

    # 检查限流
    if not _rate_limiter.is_allowed(rate_limit_key):
        logger.warning(
            f"请求被限流: {rate_limit_key}",
            extra={
                "event": "rate_limit_exceeded",
                "key": rate_limit_key,
                "path": request.url.path,
            },
        )
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "code": 429,
                "message": "请求过于频繁，请稍后再试",
                "data": None,
            },
        )

    # 添加限流信息到响应头
    response = await call_next(request)
    remaining = _rate_limiter.get_remaining(rate_limit_key)
    response.headers["X-RateLimit-Limit"] = str(_rate_limiter.requests_per_minute)
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    return response
