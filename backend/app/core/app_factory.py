from __future__ import annotations

from contextlib import asynccontextmanager
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from loguru import logger

from app.api.routes import register_api_routes
from app.core.config import load_settings
from app.core.container import build_container
from app.api.schemas import ApiResponse
from app.core.logging import configure_logging
from app.infrastructure.monitoring.metrics import PrometheusMiddleware, get_metrics
from app.infrastructure.scheduler.scheduler import create_background_scheduler
from app.modules.reservation.service import ReservationError


def create_app(
    repository_mode: str | None = None,
    database_url: str | None = None,
    enable_scheduler: bool | None = None,
    auto_seed_demo_data: bool | None = None,
) -> FastAPI:
    settings = load_settings(repository_mode, database_url, enable_scheduler, auto_seed_demo_data)

    # 配置日志
    configure_logging(
        log_level=settings.log_level,
        log_file=settings.log_file,
        enable_json=settings.log_json,
    )

    logger.info(f"启动应用 repository_mode={settings.repository_mode} scheduler={settings.enable_scheduler}")

    container = build_container(
        settings.repository_mode,
        settings.database_url,
        auto_seed_demo_data=settings.auto_seed_demo_data,
        session_ttl_minutes=settings.session_ttl_minutes,
        jwt_secret=settings.jwt_secret,
        jwt_issuer=settings.jwt_issuer,
        redis_url=settings.redis_url,
    )

    scheduler = (
        create_background_scheduler(
            container.notification_service,
            container.sign_service,
            now_provider=container.clock.now,
        )
        if settings.enable_scheduler
        else None
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if scheduler:
            scheduler.start()
        try:
            yield
        finally:
            if scheduler and scheduler.running:
                scheduler.shutdown(wait=False)

    app = FastAPI(
        title="自习座位预约系统 API",
        version="1.0.0",
        lifespan=lifespan,
        description="""
## 自习座位预约系统 API 文档

这是一个完整的自习座位预约管理系统，支持学生预约、签到、管理员管理、RBAC 权限控制等功能。

### 主要功能

- **学生端**：座位搜索、预约、签到、历史记录、智能助手
- **管理端**：自习室管理、座位管理、违约记录、通知管理
- **系统管理**：用户管理、角色权限配置、审计日志、系统参数

### 认证方式

所有需要认证的接口都使用 Bearer Token 认证：

```
Authorization: Bearer <access_token>
```

通过 `/api/auth/login` 接口获取 access token。

### 技术栈

- FastAPI + SQLAlchemy + Alembic
- MySQL / SQLite
- Redis（缓存和分布式锁）
- APScheduler（定时任务）
        """,
        contact={
            "name": "26-30组",
            "email": "support@example.com",
        },
        license_info={
            "name": "MIT",
        },
    )
    demo_page = Path(__file__).resolve().parents[1] / "static" / "review1.html"

    # CORS 配置 - 允许前端跨域请求
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:5174",
            "http://localhost:5174",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=3600,  # 预检请求缓存时间
    )

    # 请求日志中间件
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000

        # 提取用户 ID（如果有）
        user_id = None
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                token = auth_header[7:]
                user = container.auth_service.get_current_user(token)
                user_id = user.id
            except Exception:
                pass

        logger.info(
            f"{request.method} {request.url.path} {response.status_code} {duration_ms:.2f}ms",
            extra={
                "event": "api_request",
                "method": request.method,
                "path": request.url.path,
                "user_id": user_id,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    # Prometheus 指标收集中间件
    app.add_middleware(PrometheusMiddleware)

    # 请求超时中间件
    @app.middleware("http")
    async def timeout_middleware(request: Request, call_next):
        import asyncio
        try:
            return await asyncio.wait_for(call_next(request), timeout=30.0)
        except asyncio.TimeoutError:
            logger.error(f"请求超时: {request.method} {request.url.path}")
            return JSONResponse(
                status_code=504,
                content={"code": 504, "message": "请求超时", "data": None}
            )

    # 限流中间件
    from app.api.middleware.rate_limit import rate_limit_middleware

    app.middleware("http")(rate_limit_middleware)

    @app.exception_handler(ReservationError)
    async def reservation_error_handler(_, exc: ReservationError):
        return JSONResponse(
            status_code=exc.status_code,
            content=ApiResponse(code=exc.status_code, message=exc.message, data=None).model_dump(),
        )

    # 注册业务异常处理器
    from app.api.error_handlers import BusinessException, business_exception_handler, general_exception_handler

    app.add_exception_handler(BusinessException, business_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        """Prometheus 指标端点"""
        from fastapi.responses import Response

        return Response(content=get_metrics(), media_type="text/plain")

    @app.get("/demo", include_in_schema=False)
    def demo() -> FileResponse:
        return FileResponse(demo_page)

    register_api_routes(app, container)
    return app
