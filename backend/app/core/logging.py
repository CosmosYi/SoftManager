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
