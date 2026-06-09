#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

def main() -> None:
    from app.core.config import load_settings
    from app.infrastructure.persistence.seed import seed_sqlalchemy_repository
    from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository

    settings = load_settings(base_dir=ROOT_DIR)
    repo = create_sqlalchemy_repository(settings.database_url)
    seed_sqlalchemy_repository(repo, include_demo_activity=True)
    print(f"Demo data seeded into {settings.database_url}")


if __name__ == "__main__":
    main()
