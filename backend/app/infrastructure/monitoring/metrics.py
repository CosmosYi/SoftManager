"""Prometheus 指标收集"""
from __future__ import annotations

import time
from typing import Callable

from fastapi import Request, Response
from prometheus_client import Counter, Gauge, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware

# 请求计数器
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

# 请求延迟直方图
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0),
)

# 活跃请求数
ACTIVE_REQUESTS = Gauge(
    "http_requests_active",
    "Number of active HTTP requests",
)

# 业务指标
RESERVATION_CREATED = Counter(
    "reservation_created_total",
    "Total reservations created",
)

RESERVATION_CANCELLED = Counter(
    "reservation_cancelled_total",
    "Total reservations cancelled",
    ["reason"],
)

SIGN_IN_SUCCESS = Counter(
    "sign_in_success_total",
    "Total successful sign-ins",
)

SIGN_IN_FAILED = Counter(
    "sign_in_failed_total",
    "Total failed sign-ins",
    ["reason"],
)

VIOLATION_RECORDED = Counter(
    "violation_recorded_total",
    "Total violations recorded",
    ["type"],
)

# 缓存指标
CACHE_HITS = Counter(
    "cache_hits_total",
    "Total cache hits",
)

CACHE_MISSES = Counter(
    "cache_misses_total",
    "Total cache misses",
)

# 数据库连接池指标
DB_CONNECTIONS_ACTIVE = Gauge(
    "db_connections_active",
    "Number of active database connections",
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Prometheus 指标收集中间件"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # 跳过 metrics 端点本身
        if request.url.path == "/metrics":
            return await call_next(request)

        ACTIVE_REQUESTS.inc()
        start_time = time.time()

        try:
            response = await call_next(request)
            status = response.status_code
        except Exception as e:
            status = 500
            raise
        finally:
            duration = time.time() - start_time
            ACTIVE_REQUESTS.dec()

            # 记录指标
            method = request.method
            endpoint = request.url.path
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
            REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)

        return response


def get_metrics() -> bytes:
    """获取 Prometheus 格式的指标"""
    return generate_latest()


class PrometheusBusinessMetricsRecorder:
    def record_reservation_created(self) -> None:
        RESERVATION_CREATED.inc()

    def record_reservation_cancelled(self, reason: str) -> None:
        RESERVATION_CANCELLED.labels(reason=reason).inc()

    def record_sign_in_success(self) -> None:
        SIGN_IN_SUCCESS.inc()

    def record_sign_in_failed(self, reason: str) -> None:
        SIGN_IN_FAILED.labels(reason=reason).inc()

    def record_violation_recorded(self, violation_type: str) -> None:
        VIOLATION_RECORDED.labels(type=violation_type).inc()
