"""监控指标端点"""
from fastapi import APIRouter
from loguru import logger

router = APIRouter(prefix="/metrics", tags=["监控"])


@router.get("/health")
def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "seat-reservation-api",
        "version": "0.1.0",
    }


@router.get("/cache/stats")
def cache_stats(container):
    """缓存统计"""
    try:
        stats = container.cache.get_stats()
        return {
            "status": "ok",
            "data": stats,
        }
    except Exception as e:
        logger.error(f"获取缓存统计失败: {e}")
        return {
            "status": "error",
            "message": str(e),
        }


@router.get("/system/info")
def system_info():
    """系统信息"""
    import platform
    import sys

    return {
        "python_version": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
    }
