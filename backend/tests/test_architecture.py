from __future__ import annotations

from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1] / "app"


def _python_files(root: Path) -> list[Path]:
    return [path for path in root.rglob("*.py") if "__pycache__" not in path.parts]


def test_business_modules_do_not_import_infrastructure_directly() -> None:
    violations = []
    for path in _python_files(APP_DIR / "modules"):
        content = path.read_text(encoding="utf-8")
        if "app.infrastructure" in content:
            violations.append(str(path.relative_to(APP_DIR)))

    assert violations == []


def test_core_helpers_do_not_import_infrastructure_directly() -> None:
    allowed_composition_roots = {
        APP_DIR / "core" / "app_factory.py",
        APP_DIR / "core" / "container.py",
    }
    violations = []

    for path in _python_files(APP_DIR / "core"):
        if path in allowed_composition_roots:
            continue
        content = path.read_text(encoding="utf-8")
        if "app.infrastructure" in content:
            violations.append(str(path.relative_to(APP_DIR)))

    assert violations == []


def test_shared_exceptions_do_not_live_in_feature_modules() -> None:
    reservation_service = APP_DIR / "modules" / "reservation" / "service.py"
    content = reservation_service.read_text(encoding="utf-8")

    assert "class AppError" not in content
    assert "from app.core.exceptions import AppError" in content


def test_no_reexport_only_backend_modules() -> None:
    unexpected_paths = [
        APP_DIR / "domain" / "constants.py",
        APP_DIR / "infrastructure" / "persistence" / "repository.py",
    ]
    existing_paths = [path.relative_to(APP_DIR).as_posix() for path in unexpected_paths if path.exists()]

    assert existing_paths == []


def test_database_files_are_not_tracked_by_git() -> None:
    import subprocess

    repo_root = APP_DIR.parents[1]
    result = subprocess.run(
        ["git", "ls-files", "*.db"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == ""


def test_admin_routes_are_split_by_management_area() -> None:
    routes_dir = APP_DIR / "api" / "routes"
    expected_route_modules = [
        "admin_rbac.py",
        "admin_reservations.py",
        "admin_rooms.py",
        "admin_seats.py",
        "admin_system.py",
    ]

    missing_modules = [module for module in expected_route_modules if not (routes_dir / module).exists()]
    admin_entrypoint = (routes_dir / "admin.py").read_text(encoding="utf-8")

    assert missing_modules == []
    assert "@app." not in admin_entrypoint


def test_demo_seed_data_is_kept_out_of_repository_implementations() -> None:
    repository_files = [
        APP_DIR / "infrastructure" / "persistence" / "inmemory.py",
        APP_DIR / "infrastructure" / "persistence" / "sqlalchemy_repository.py",
    ]

    violations = []
    for path in repository_files:
        content = path.read_text(encoding="utf-8")
        if "def seed_repository" in content or "def seed_sqlalchemy_repository" in content:
            violations.append(str(path.relative_to(APP_DIR)))

    assert violations == []


def test_sqlalchemy_repository_entrypoint_only_composes_persistence_operations() -> None:
    repository_entrypoint = APP_DIR / "infrastructure" / "persistence" / "sqlalchemy_repository.py"
    content = repository_entrypoint.read_text(encoding="utf-8")
    business_method_names = [
        "def get_user(",
        "def list_rooms(",
        "def create_reservation(",
        "def create_notification(",
        "def list_system_parameters(",
    ]

    assert [method for method in business_method_names if method in content] == []
    assert "class SQLAlchemyRepository(" in content
    assert "SQLAlchemyAuthOperations" in content
    assert "SQLAlchemyRoomSeatOperations" in content
    assert "SQLAlchemyReservationOperations" in content
    assert "SQLAlchemyRecordOperations" in content
