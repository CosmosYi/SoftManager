from __future__ import annotations

from dataclasses import dataclass

from app.core.clock import Clock, SystemClock
from app.domain.ports import Repository
from app.infrastructure.cache.client import CacheClient
from app.infrastructure.lock.distributed import DistributedLock
from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.seed import seed_repository, seed_sqlalchemy_repository
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.modules.admin.service import AdminService
from app.modules.assistant.intent_provider import build_intent_provider_from_env
from app.modules.assistant.service import AgentReservationService, AssistantService
from app.modules.audit.service import AuditLogService
from app.modules.auth.service import AuthService
from app.modules.notification.service import NotificationService
from app.modules.rbac.service import RbacService
from app.modules.reservation.service import ReservationService
from app.modules.signin.service import SignInService
from app.modules.system.service import SystemService


@dataclass
class ServiceContainer:
    repo: Repository
    cache: CacheClient
    clock: Clock
    reservation_service: ReservationService
    auth_service: AuthService
    admin_service: AdminService
    sign_service: SignInService
    notification_service: NotificationService
    audit_log_service: AuditLogService
    rbac_service: RbacService
    assistant_service: AssistantService
    agent_service: AgentReservationService
    system_service: SystemService


def build_repository(repository_mode: str, database_url: str, auto_seed_demo_data: bool = False) -> Repository:
    if repository_mode == "sqlalchemy":
        repo = create_sqlalchemy_repository(database_url)
        if auto_seed_demo_data:
            seed_sqlalchemy_repository(repo)
        return repo

    repo = InMemoryRepository()
    seed_repository(repo)
    return repo


def build_container(
    repository_mode: str,
    database_url: str,
    auto_seed_demo_data: bool = False,
    session_ttl_minutes: int = 120,
    jwt_secret: str = "dev-jwt-secret-change-me",
    jwt_issuer: str = "seat-reservation",
    redis_url: str | None = None,
) -> ServiceContainer:
    repo = build_repository(repository_mode, database_url, auto_seed_demo_data=auto_seed_demo_data)
    cache = CacheClient(redis_url)
    clock = SystemClock()

    # 初始化分布式锁（使用与缓存相同的 Redis 连接）
    lock = DistributedLock(cache.client if cache.enabled else None)

    intent_provider = build_intent_provider_from_env()
    reservation_service = ReservationService(repo, lock=lock, now_provider=clock.now)
    return ServiceContainer(
        repo=repo,
        cache=cache,
        clock=clock,
        reservation_service=reservation_service,
        auth_service=AuthService(
            repo,
            session_ttl_minutes=session_ttl_minutes,
            jwt_secret=jwt_secret,
            jwt_issuer=jwt_issuer,
            now_provider=clock.now,
            cache=cache,
        ),
        admin_service=AdminService(repo, cache=cache),
        sign_service=SignInService(repo, now_provider=clock.now),
        notification_service=NotificationService(repo, now_provider=clock.now),
        audit_log_service=AuditLogService(repo, now_provider=clock.now),
        rbac_service=RbacService(repo, cache=cache),
        assistant_service=AssistantService(repo, intent_provider=intent_provider, now_provider=clock.now),
        agent_service=AgentReservationService(
            repo,
            intent_provider=intent_provider,
            reservation_service=reservation_service,
            now_provider=clock.now,
        ),
        system_service=SystemService(repo, today_provider=lambda: clock.now().date()),
    )
