"""结构化日志配置"""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger


def configure_logging(
    log_level: str = "INFO",
    log_file: str | None = None,
    enable_json: bool = False,
) -> None:
    """
    配置结构化日志

    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR)
        log_file: 日志文件路径，None 则只输出到控制台
        enable_json: 是否使用 JSON 格式（生产环境推荐）
    """
    # 移除默认 handler
    logger.remove()

    # 控制台输出
    if enable_json:
        logger.add(
            sys.stderr,
            level=log_level,
            serialize=True,  # JSON 格式
            backtrace=True,
            diagnose=True,
        )
    else:
        logger.add(
            sys.stderr,
            level=log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            colorize=True,
            backtrace=True,
            diagnose=True,
        )

    # 文件输出
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        logger.add(
            log_file,
            level=log_level,
            rotation="100 MB",  # 日志轮转
            retention="30 days",  # 保留 30 天
            compression="zip",  # 压缩旧日志
            serialize=enable_json,
            backtrace=True,
            diagnose=True,
        )


def get_logger(name: str):
    """获取带上下文的 logger"""
    return logger.bind(module=name)


# 业务日志辅助函数
def log_reservation_created(student_id: int, seat_id: int, reservation_id: int, start_at, end_at):
    """记录预约创建"""
    logger.info(
        "预约创建成功",
        extra={
            "event": "reservation_created",
            "student_id": student_id,
            "seat_id": seat_id,
            "reservation_id": reservation_id,
            "start_at": str(start_at),
            "end_at": str(end_at),
        },
    )


def log_reservation_cancelled(student_id: int, reservation_id: int, reason: str):
    """记录预约取消"""
    logger.info(
        "预约取消",
        extra={
            "event": "reservation_cancelled",
            "student_id": student_id,
            "reservation_id": reservation_id,
            "reason": reason,
        },
    )


def log_sign_in(student_id: int, reservation_id: int, room_id: int):
    """记录签到"""
    logger.info(
        "签到成功",
        extra={
            "event": "sign_in",
            "student_id": student_id,
            "reservation_id": reservation_id,
            "room_id": room_id,
        },
    )


def log_violation(student_id: int, reservation_id: int, violation_type: str):
    """记录违约"""
    logger.warning(
        "违约记录",
        extra={
            "event": "violation",
            "student_id": student_id,
            "reservation_id": reservation_id,
            "violation_type": violation_type,
        },
    )


def log_permission_denied(user_id: int, permission: str, endpoint: str):
    """记录权限拒绝"""
    logger.warning(
        "权限拒绝",
        extra={
            "event": "permission_denied",
            "user_id": user_id,
            "permission": permission,
            "endpoint": endpoint,
        },
    )


def log_api_request(method: str, path: str, user_id: int | None, status_code: int, duration_ms: float):
    """记录 API 请求"""
    logger.info(
        "API 请求",
        extra={
            "event": "api_request",
            "method": method,
            "path": path,
            "user_id": user_id,
            "status_code": status_code,
            "duration_ms": duration_ms,
        },
    )
