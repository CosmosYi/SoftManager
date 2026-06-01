from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


def _read_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _has_env_file(path: Path, app_env: str) -> bool:
    return (path / ".env").exists() or (path / f".env.{app_env}").exists()


def _default_env_dir(current_dir: Path, app_env: str) -> Path:
    if _has_env_file(current_dir, app_env):
        return current_dir
    if current_dir.name == "backend" and _has_env_file(current_dir.parent, app_env):
        return current_dir.parent
    return current_dir


@dataclass(frozen=True)
class Settings:
    app_env: str = "dev"
    repository_mode: str = "sqlalchemy"
    database_url: str = "sqlite:///./seat_reservation.db"
    enable_scheduler: bool = True
    auto_seed_demo_data: bool = False
    session_ttl_minutes: int = 1440  # 24 hours
    jwt_secret: str = "dev-jwt-secret-change-me"
    jwt_issuer: str = "seat-reservation"
    log_level: str = "INFO"
    log_file: str | None = None
    log_json: bool = False
    redis_url: str | None = None


def load_settings(
    repository_mode: str | None = None,
    database_url: str | None = None,
    enable_scheduler: bool | None = None,
    auto_seed_demo_data: bool | None = None,
    base_dir: str | Path | None = None,
) -> Settings:
    app_env = os.getenv("APP_ENV", "dev")
    cwd = Path(base_dir) if base_dir is not None else Path.cwd()
    root_dir = cwd if base_dir is not None else _default_env_dir(cwd, app_env)
    file_values = {
        **_read_env_file(root_dir / ".env"),
        **_read_env_file(root_dir / f".env.{app_env}"),
    }

    def get_value(key: str, default: str | None = None) -> str | None:
        return os.getenv(key, file_values.get(key, default))

    settings = Settings(
        app_env=app_env,
        repository_mode=repository_mode or get_value("SEAT_REPOSITORY", "sqlalchemy") or "sqlalchemy",
        database_url=database_url or get_value("DATABASE_URL", "sqlite:///./seat_reservation.db") or "sqlite:///./seat_reservation.db",
        enable_scheduler=enable_scheduler if enable_scheduler is not None else (get_value("ENABLE_SCHEDULER", "1") == "1"),
        auto_seed_demo_data=(
            auto_seed_demo_data
            if auto_seed_demo_data is not None
            else (get_value("AUTO_SEED_DEMO_DATA", "0") == "1")
        ),
        session_ttl_minutes=int(get_value("SESSION_TTL_MINUTES", "1440") or "1440"),
        jwt_secret=get_value("JWT_SECRET", "dev-jwt-secret-change-me") or "dev-jwt-secret-change-me",
        jwt_issuer=get_value("JWT_ISSUER", "seat-reservation") or "seat-reservation",
        log_level=get_value("LOG_LEVEL", "INFO") or "INFO",
        log_file=get_value("LOG_FILE"),
        log_json=(get_value("LOG_JSON", "0") == "1"),
        redis_url=get_value("REDIS_URL"),
    )

    # 生产环境安全检查
    if settings.app_env == "prod":
        if settings.jwt_secret == "dev-jwt-secret-change-me":
            raise ValueError(
                "生产环境必须设置 JWT_SECRET 环境变量！\n"
                "请使用以下命令生成安全的密钥：\n"
                "  python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )
        if "sqlite" in settings.database_url.lower():
            raise ValueError("生产环境不建议使用 SQLite，请使用 MySQL 或 PostgreSQL")

    return settings
