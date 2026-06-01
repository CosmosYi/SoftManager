# Stability Structure Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Repair backend architecture migration leftovers that break migrations, scripts, and environment-file discovery.

**Architecture:** Keep the current split architecture intact. Update callers that still reference removed legacy modules, then add focused regression checks so those old imports and working-directory-sensitive config behavior do not return.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, pytest, PowerShell/Git.

---

## File Map

- Modify: `backend/alembic/env.py`
  - Responsibility: Alembic metadata bootstrap for migration commands.
- Modify: `backend/tests/test_architecture_layout.py`
  - Responsibility: static architecture regression tests for removed legacy imports.
- Modify: `scripts/seed_demo_data.py`
  - Responsibility: root-level demo data seeding script.
- Modify: `backend/scripts/init_test_data.py`
  - Responsibility: backend-local test data initialization script.
- Modify: `scripts/pre-deploy-check.sh`
  - Responsibility: production preflight checks.
- Modify: `backend/app/core/config.py`
  - Responsibility: environment-file loading and settings construction.
- Modify: `backend/tests/test_config_env.py`
  - Responsibility: config loading regression tests.

## Task 1: Alembic Metadata Import

**Files:**

- Modify: `backend/tests/test_architecture_layout.py`
- Modify: `backend/alembic/env.py`

- [ ] **Step 1: Write the failing architecture test**

Add this test to `backend/tests/test_architecture_layout.py`:

```python
def test_alembic_env_uses_current_sqlalchemy_metadata() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    env_py = backend_dir / "alembic" / "env.py"

    content = env_py.read_text(encoding="utf-8")

    assert "from app.database import Base" not in content
    assert "from app.infrastructure.persistence.sqlalchemy_repository import Base" in content
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd backend
python -m pytest tests/test_architecture_layout.py::test_alembic_env_uses_current_sqlalchemy_metadata -q
```

Expected: FAIL because `backend/alembic/env.py` still imports `Base` from `app.database`.

- [ ] **Step 3: Update Alembic import**

Change `backend/alembic/env.py` from:

```python
from app.database import Base
```

to:

```python
from app.infrastructure.persistence.sqlalchemy_repository import Base
```

- [ ] **Step 4: Run targeted verification**

Run:

```bash
cd backend
python -m pytest tests/test_architecture_layout.py::test_alembic_env_uses_current_sqlalchemy_metadata -q
```

Expected: PASS.

If local SQLAlchemy is older than 2.0 and import verification fails with `DeclarativeBase` import errors, install project dependencies or report that dependency mismatch separately.

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_architecture_layout.py backend/alembic/env.py
git commit -m "fix: point alembic at current metadata"
```

## Task 2: Operational Script Imports

**Files:**

- Modify: `backend/tests/test_architecture_layout.py`
- Modify: `scripts/seed_demo_data.py`
- Modify: `backend/scripts/init_test_data.py`
- Modify: `scripts/pre-deploy-check.sh`

- [ ] **Step 1: Write the failing static import test**

Add this test to `backend/tests/test_architecture_layout.py`:

```python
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
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd backend
python -m pytest tests/test_architecture_layout.py::test_operational_scripts_do_not_import_legacy_backend_modules -q
```

Expected: FAIL with offenders for `scripts/seed_demo_data.py`, `backend/scripts/init_test_data.py`, and `scripts/pre-deploy-check.sh`.

- [ ] **Step 3: Update `scripts/seed_demo_data.py` imports**

Replace the legacy imports with:

```python
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.infrastructure.security.jwt import hash_password
```

Replace the late import:

```python
from app.modules.reservation.service import ReservationService
```

- [ ] **Step 4: Update `backend/scripts/init_test_data.py` imports**

Replace model imports with:

```python
from app.infrastructure.persistence.sqlalchemy_repository import (
    Base,
    OpeningRuleModel,
    SeatModel,
    StudyRoomModel,
    SystemParameterModel,
    UserModel,
)
from app.infrastructure.security.jwt import hash_password
```

- [ ] **Step 5: Update `scripts/pre-deploy-check.sh` inline import**

Replace:

```python
from app.database import create_sqlalchemy_repository
```

with:

```python
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
```

- [ ] **Step 6: Run targeted verification**

Run:

```bash
cd backend
python -m pytest tests/test_architecture_layout.py::test_operational_scripts_do_not_import_legacy_backend_modules -q
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/tests/test_architecture_layout.py scripts/seed_demo_data.py backend/scripts/init_test_data.py scripts/pre-deploy-check.sh
git commit -m "fix: update operational script imports"
```

## Task 3: Stable Environment File Discovery

**Files:**

- Modify: `backend/tests/test_config_env.py`
- Modify: `backend/app/core/config.py`

- [ ] **Step 1: Write the failing config discovery test**

Add this test to `backend/tests/test_config_env.py`:

```python
def test_load_settings_discovers_parent_env_when_running_from_backend(tmp_path, monkeypatch) -> None:
    repo_root = tmp_path / "repo"
    backend_dir = repo_root / "backend"
    backend_dir.mkdir(parents=True)
    (repo_root / ".env.dev").write_text(
        "\n".join(
            [
                "DATABASE_URL=sqlite:///./from-root-env.db",
                "ENABLE_SCHEDULER=0",
                "SESSION_TTL_MINUTES=77",
            ]
        ),
        encoding="utf-8",
    )

    monkeypatch.chdir(backend_dir)
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ENABLE_SCHEDULER", raising=False)
    monkeypatch.delenv("SESSION_TTL_MINUTES", raising=False)

    settings = load_settings()

    assert settings.database_url == "sqlite:///./from-root-env.db"
    assert settings.enable_scheduler is False
    assert settings.session_ttl_minutes == 77
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd backend
python -m pytest tests/test_config_env.py::test_load_settings_discovers_parent_env_when_running_from_backend -q
```

Expected: FAIL because `load_settings()` currently reads `.env.dev` only from the current working directory.

- [ ] **Step 3: Add default env-root helper**

In `backend/app/core/config.py`, add:

```python
def _has_env_file(path: Path, app_env: str) -> bool:
    return (path / ".env").exists() or (path / f".env.{app_env}").exists()


def _default_env_dir(current_dir: Path, app_env: str) -> Path:
    if _has_env_file(current_dir, app_env):
        return current_dir
    if current_dir.name == "backend" and _has_env_file(current_dir.parent, app_env):
        return current_dir.parent
    return current_dir
```

Then change:

```python
root_dir = Path(base_dir) if base_dir is not None else Path.cwd()
```

to:

```python
cwd = Path(base_dir) if base_dir is not None else Path.cwd()
root_dir = cwd if base_dir is not None else _default_env_dir(cwd, app_env)
```

Make sure `app_env = os.getenv("APP_ENV", "dev")` is assigned before calling `_default_env_dir`.

- [ ] **Step 4: Run targeted verification**

Run:

```bash
cd backend
python -m pytest tests/test_config_env.py::test_load_settings_discovers_parent_env_when_running_from_backend -q
```

Expected: PASS.

- [ ] **Step 5: Run config test file**

Run:

```bash
cd backend
python -m pytest tests/test_config_env.py -q
```

Expected: PASS for all config tests.

- [ ] **Step 6: Commit**

```bash
git add backend/tests/test_config_env.py backend/app/core/config.py
git commit -m "fix: load root env files from backend cwd"
```

## Task 4: Final Stability Verification

**Files:**

- No source edits expected unless verification reveals a defect.

- [ ] **Step 1: Run focused regression suite**

Run:

```bash
cd backend
python -m pytest tests/test_architecture_layout.py tests/test_config_env.py -q
```

Expected: PASS.

- [ ] **Step 2: Run Alembic smoke command**

Run:

```bash
cd backend
python -m alembic current
```

Expected: command imports `alembic/env.py` successfully. It may print no revision if the local SQLite database is empty, but it should not fail with `ModuleNotFoundError: No module named 'app.database'`.

- [ ] **Step 3: Inspect remaining legacy imports**

Run:

```bash
rg "app\.database|from app\.security|from app\.services|import app\.security|import app\.services" backend scripts docs -n
```

Expected: no runtime code or operational script matches. Documentation matches can remain only if they describe old architecture; prefer updating docs if they appear in current how-to instructions.

- [ ] **Step 4: Commit documentation note if needed**

If Task 4 Step 3 finds stale current-use documentation, update the relevant docs and commit:

```bash
git add README.md docs/TECHNICAL_ARCHITECTURE.md docs/architecture/04-database-design.md docs/MYSQL_PRODUCTION_SETUP.md docs/REVIEW2_DEMO.md
git commit -m "docs: align stability references with split architecture"
```

If no docs need changes, make no commit for this task.
