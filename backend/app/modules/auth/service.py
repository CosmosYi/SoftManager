from __future__ import annotations

from datetime import datetime, timedelta

from loguru import logger

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.security.jwt import decode_jwt, issue_jwt
from app.modules.reservation.service import ReservationError


class AuthService:
    def __init__(
        self,
        repo: InMemoryRepository,
        session_ttl_minutes: int = 120,
        jwt_secret: str = "dev-jwt-secret-change-me",
        jwt_issuer: str = "seat-reservation",
        now_provider=None,
        cache=None,
    ) -> None:
        self.repo = repo
        self.session_ttl_minutes = session_ttl_minutes
        self.jwt_secret = jwt_secret
        self.jwt_issuer = jwt_issuer
        self.now_provider = now_provider or datetime.now
        self.cache = cache

    def login(self, username: str, password: str) -> tuple[str, object]:
        user = self.repo.authenticate_user(username, password)
        if user is None:
            raise ReservationError("用户名或密码错误", 401)
        now = self.now_provider()
        expires_at = now + timedelta(minutes=self.session_ttl_minutes)
        session_id = self.repo.create_session(user.id, created_at=now, expires_at=expires_at)
        token = issue_jwt(
            subject=str(user.id),
            session_id=session_id,
            expires_at=expires_at,
            secret=self.jwt_secret,
            issuer=self.jwt_issuer,
            issued_at=now,
        )
        return token, user

    def get_current_user(self, token: str):
        now = self.now_provider()
        try:
            payload = decode_jwt(token, secret=self.jwt_secret, issuer=self.jwt_issuer, now=now)
            session_id = str(payload["sid"])
        except ValueError:
            session_id = token

        user = self.repo.get_user_by_token(session_id, now)
        if user is None:
            raise ReservationError("未登录或登录已过期", 401)
        return user

    def get_permissions(self, user_id: int) -> list[str]:
        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            cache_key = CacheKeys.user_permissions(user_id)
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"从缓存返回用户权限: user_id={user_id}")
                return cached

        permissions = self.repo.get_permissions_for_user(user_id)

        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            cache_key = CacheKeys.user_permissions(user_id)
            self.cache.set(cache_key, permissions, ttl=600)

        return permissions


__all__ = ["AuthService"]
