# Stability Structure Cleanup Design

## Purpose

This cleanup focuses on stability issues caused by an incomplete architecture migration. The current backend source has moved from legacy modules such as `app.database`, `app.security`, and `app.services` into `app.infrastructure.*` and `app.modules.*`, but Alembic and several operational scripts still import the old paths. The backend configuration loader also depends on the current working directory, which makes `.env` loading differ between root-level commands and `cd backend` commands.

The goal is to make database migration, demo/test data initialization, pre-deploy checks, and backend startup paths reliable without changing business behavior.

## Scope

In scope:

- Fix Alembic metadata import so `python -m alembic current` and migration commands load the current SQLAlchemy models.
- Fix scripts that still import removed legacy modules.
- Make configuration discovery stable when code runs from either the repository root or `backend/`.
- Add focused regression tests for configuration path discovery and architecture import compatibility.
- Keep every logical change in a separate commit after verification.

Out of scope:

- Frontend directory migration from `views/components` to `modules/shared`.
- Large-scale backend service refactors.
- Schema redesign or database table changes.
- Rewriting deployment architecture.

## Current Problems

### Alembic Entry Point

`backend/alembic/env.py` imports `Base` from `app.database`, but that module no longer exists. The current declarative base is defined in `app.infrastructure.persistence.sqlalchemy_repository`.

Expected result: Alembic should import the current `Base` and use `Base.metadata` for migration inspection.

### Operational Scripts

The following files still reference legacy module paths:

- `scripts/seed_demo_data.py`
- `backend/scripts/init_test_data.py`
- `scripts/pre-deploy-check.sh`

Expected result: scripts should import from current module locations:

- `app.infrastructure.persistence.sqlalchemy_repository`
- `app.infrastructure.security.jwt`
- `app.modules.reservation.service`

### Configuration Loading

`load_settings()` reads `.env` files from `Path.cwd()` unless `base_dir` is passed. Root-level `.env.dev` exists, but Makefile-style backend startup runs after `cd backend`, so environment-specific files can be missed.

Expected result: default configuration loading should discover the repository root when called from `backend/`, while preserving explicit `base_dir` behavior in tests and tools.

## Design

### Backend Migration Metadata

Update `backend/alembic/env.py` to import `Base` from `app.infrastructure.persistence.sqlalchemy_repository`. No schema changes are needed. This is an import-boundary repair only.

### Script Imports

Update scripts to use current module paths. Keep script behavior and output intact where possible.

For `scripts/seed_demo_data.py`, replace:

- `app.database.create_sqlalchemy_repository`
- `app.security.hash_password`
- `app.services.ReservationService`

with:

- `app.infrastructure.persistence.sqlalchemy_repository.create_sqlalchemy_repository`
- `app.infrastructure.security.jwt.hash_password`
- `app.modules.reservation.service.ReservationService`

For `backend/scripts/init_test_data.py`, replace model and utility imports with the current SQLAlchemy repository module and JWT security module.

For `scripts/pre-deploy-check.sh`, update the inline Python database import.

### Configuration Root Discovery

Introduce a small helper in `backend/app/core/config.py` that chooses the default environment file directory:

1. If `base_dir` is provided, use it exactly.
2. Otherwise, inspect `Path.cwd()`.
3. If the current directory contains `.env` or `.env.<APP_ENV>`, use it.
4. If the current directory is `backend/` and its parent contains `.env` or `.env.<APP_ENV>`, use the parent.
5. Otherwise, keep the existing current-directory fallback.

This keeps explicit tests deterministic and makes common developer commands stable.

## Testing Strategy

Add or update focused tests:

- `backend/tests/test_architecture_layout.py`: assert Alembic and operational scripts no longer reference legacy module paths.
- `backend/tests/test_config_env.py`: assert `load_settings()` can discover root `.env.<APP_ENV>` when called from `backend/`, using a temporary repository-like directory.

Manual verification commands:

- `python -m pytest tests/test_architecture_layout.py tests/test_config_env.py -q`
- `python -m alembic current`

If local dependencies are missing or outdated, document the exact blocker and still verify with import/static tests where possible.

## Commit Plan

Commit 1: design document.

Commit 2: implementation plan.

Commit 3: Alembic metadata import and regression check.

Commit 4: script import cleanup and regression check.

Commit 5: configuration root discovery and regression test.

Commit 6, only if needed: documentation note for stable startup/migration commands.

Each commit should contain one coherent change and should be preceded by the narrowest relevant verification command.
