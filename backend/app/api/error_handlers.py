"""错误处理中间件和异常类"""
from __future__ import annotations

from enum import Enum

from fastapi import Request, status
from fastapi.responses import JSONResponse
from loguru import logger


class ErrorCode(Enum):
    """错误码枚举"""

    # 通用错误 1xxx
    SUCCESS = (0, "成功")
    BAD_REQUEST = (1000, "请求参数错误")
    UNAUTHORIZED = (1001, "未登录或登录已过期")
    FORBIDDEN = (1002, "无权限访问")
    NOT_FOUND = (1003, "资源不存在")
    INTERNAL_ERROR = (1004, "服务器内部错误")

    # 预约相关错误 2xxx
    RESERVATION_CONFLICT = (2001, "该座位在所选时间段已被预约")
    RESERVATION_DURATION_EXCEEDED = (2002, "预约时长超过限制")
    RESERVATION_TIME_INVALID = (2003, "预约时间无效")
    RESERVATION_NOT_FOUND = (2004, "预约不存在")
    RESERVATION_CANNOT_CANCEL = (2005, "当前预约状态不可取消")

    # 签到相关错误 3xxx
    SIGN_IN_CODE_INVALID = (3001, "签到编码错误")
    SIGN_IN_TIME_INVALID = (3002, "当前不在签到时间窗口内")
    SIGN_IN_STATUS_INVALID = (3003, "当前预约状态不可签到")

    # 权限相关错误 4xxx
    PERMISSION_DENIED = (4001, "无权限执行该操作")
    ROLE_NOT_FOUND = (4002, "角色不存在")
    USER_NOT_FOUND = (4003, "用户不存在")

    # 资源相关错误 5xxx
    ROOM_NOT_FOUND = (5001, "自习室不存在")
    SEAT_NOT_FOUND = (5002, "座位不存在")
    SEAT_DISABLED = (5003, "座位不可用")
    ROOM_NOT_OPEN = (5004, "自习室未开放")

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message


class BusinessException(Exception):
    """业务异常基类"""

    def __init__(
        self,
        error_code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        message: str | None = None,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict | None = None,
    ):
        self.error_code = error_code
        self.message = message or error_code.message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ReservationConflictException(BusinessException):
    """预约冲突异常"""

    def __init__(self, message: str | None = None):
        super().__init__(
            error_code=ErrorCode.RESERVATION_CONFLICT,
            message=message,
            status_code=status.HTTP_409_CONFLICT,
        )


class UnauthorizedException(BusinessException):
    """未授权异常"""

    def __init__(self, message: str | None = None):
        super().__init__(
            error_code=ErrorCode.UNAUTHORIZED,
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class ForbiddenException(BusinessException):
    """禁止访问异常"""

    def __init__(self, message: str | None = None):
        super().__init__(
            error_code=ErrorCode.FORBIDDEN,
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class NotFoundException(BusinessException):
    """资源不存在异常"""

    def __init__(self, message: str | None = None):
        super().__init__(
            error_code=ErrorCode.NOT_FOUND,
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
        )


async def business_exception_handler(request: Request, exc: BusinessException) -> JSONResponse:
    """业务异常处理器"""
    logger.warning(
        f"业务异常: {exc.error_code.name}",
        extra={
            "event": "business_exception",
            "error_code": exc.error_code.code,
            "message": exc.message,
            "path": request.url.path,
            "details": exc.details,
        },
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.error_code.code,
            "message": exc.message,
            "data": None,
            "details": exc.details,
        },
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """通用异常处理器"""
    logger.error(
        f"未捕获异常: {type(exc).__name__}",
        extra={
            "event": "unhandled_exception",
            "exception_type": type(exc).__name__,
            "message": str(exc),
            "path": request.url.path,
        },
        exc_info=exc,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": ErrorCode.INTERNAL_ERROR.code,
            "message": "服务器内部错误，请稍后重试",
            "data": None,
        },
    )
