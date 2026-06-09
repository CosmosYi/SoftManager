from textwrap import dedent

from app.core.config import load_settings


def test_load_settings_reads_app_env_file(monkeypatch, tmp_path) -> None:
    env_dir = tmp_path / "env"
    env_dir.mkdir()
    (env_dir / ".env").write_text("SESSION_TTL_MINUTES=120\n", encoding="utf-8")
    (env_dir / ".env.test").write_text(
        dedent(
            """
            DATABASE_URL=sqlite:///./test.db
            ENABLE_SCHEDULER=0
            JWT_SECRET=test-secret
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("APP_ENV", "test")

    settings = load_settings(base_dir=env_dir)

    assert settings.database_url == "sqlite:///./test.db"
    assert settings.enable_scheduler is False
    assert settings.jwt_secret == "test-secret"
    assert settings.session_ttl_minutes == 120


def test_environment_variables_override_env_files(monkeypatch, tmp_path) -> None:
    env_dir = tmp_path / "env"
    env_dir.mkdir()
    (env_dir / ".env").write_text("SESSION_TTL_MINUTES=120\n", encoding="utf-8")
    (env_dir / ".env.prod").write_text("SESSION_TTL_MINUTES=1440\nJWT_SECRET=prod-secret-key\nDATABASE_URL=mysql://user:pass@localhost/db\n", encoding="utf-8")

    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("SESSION_TTL_MINUTES", "30")
    monkeypatch.setenv("JWT_SECRET", "override-secret")

    settings = load_settings(base_dir=env_dir)

    assert settings.session_ttl_minutes == 30
    assert settings.jwt_secret == "override-secret"


def test_cors_origins_can_be_configured_from_environment(monkeypatch, tmp_path) -> None:
    env_dir = tmp_path / "env"
    env_dir.mkdir()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173,https://example.com")

    settings = load_settings(base_dir=env_dir)

    assert settings.cors_origins == ("http://localhost:5173", "https://example.com")
