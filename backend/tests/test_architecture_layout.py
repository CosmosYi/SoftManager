from pathlib import Path


def test_backend_uses_split_architecture_layout() -> None:
    app_dir = Path(__file__).resolve().parents[1] / "app"

    expected_paths = [
        app_dir / "api" / "dependencies.py",
        app_dir / "api" / "error_handlers.py",
        app_dir / "api" / "route_context.py",
        app_dir / "api" / "routes" / "__init__.py",
        app_dir / "api" / "routes" / "auth.py",
        app_dir / "api" / "routes" / "reservation.py",
        app_dir / "api" / "routes" / "admin.py",
        app_dir / "api" / "routes" / "assistant.py",
        app_dir / "api" / "routes" / "system.py",
        app_dir / "domain" / "models.py",
        app_dir / "domain" / "constants.py",
        app_dir / "modules" / "auth" / "service.py",
        app_dir / "modules" / "reservation" / "service.py",
        app_dir / "modules" / "admin" / "service.py",
        app_dir / "modules" / "assistant" / "service.py",
        app_dir / "modules" / "assistant" / "intent_provider.py",
        app_dir / "modules" / "notification" / "service.py",
        app_dir / "modules" / "signin" / "service.py",
        app_dir / "modules" / "audit" / "service.py",
        app_dir / "modules" / "rbac" / "service.py",
        app_dir / "infrastructure" / "persistence" / "repository.py",
        app_dir / "infrastructure" / "persistence" / "inmemory.py",
        app_dir / "infrastructure" / "persistence" / "sqlalchemy_repository.py",
        app_dir / "infrastructure" / "persistence" / "seed.py",
        app_dir / "infrastructure" / "cache" / "client.py",
        app_dir / "infrastructure" / "lock" / "distributed.py",
        app_dir / "infrastructure" / "monitoring" / "metrics.py",
        app_dir / "infrastructure" / "scheduler" / "scheduler.py",
        app_dir / "infrastructure" / "security" / "jwt.py",
    ]

    missing_paths = [path.relative_to(app_dir).as_posix() for path in expected_paths if not path.exists()]

    assert missing_paths == []


def test_backend_does_not_keep_legacy_service_or_route_modules() -> None:
    app_dir = Path(__file__).resolve().parents[1] / "app"

    unexpected_paths = [
        app_dir / "modules" / "legacy_services.py",
        app_dir / "api" / "routes" / "legacy.py",
        app_dir / "api" / "routes" / "support.py",
    ]

    existing_paths = [path.relative_to(app_dir).as_posix() for path in unexpected_paths if path.exists()]

    assert existing_paths == []


def test_alembic_env_uses_current_sqlalchemy_metadata() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    env_py = backend_dir / "alembic" / "env.py"

    content = env_py.read_text(encoding="utf-8")

    assert "from app.database import Base" not in content
    assert "from app.infrastructure.persistence.sqlalchemy_repository import Base" in content


def test_operational_scripts_do_not_import_legacy_backend_modules() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    script_paths = [
        repo_root / "scripts" / "seed_demo_data.py",
        repo_root / "backend" / "scripts" / "init_test_data.py",
        repo_root / "scripts" / "pre-deploy-check.sh",
    ]
    legacy_imports = [
        "from app.database",
        "import app.database",
        "from app.security",
        "import app.security",
        "from app.services",
        "import app.services",
    ]

    offenders: list[str] = []
    for path in script_paths:
        content = path.read_text(encoding="utf-8")
        for legacy_import in legacy_imports:
            if legacy_import in content:
                offenders.append(f"{path.relative_to(repo_root).as_posix()}: {legacy_import}")

    assert offenders == []
