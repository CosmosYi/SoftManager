from datetime import datetime

import pytest

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.seed import seed_repository, seed_sqlalchemy_repository
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.modules.auth.service import AuthService
from app.core.exceptions import AppError
from app.modules.reservation.service import ReservationService


def test_seeded_users_store_hashed_passwords() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)

    user = repo.get_user_by_username("student001")

    assert user is not None
    assert user.password != "pass123"
    assert user.password.startswith("pbkdf2_sha256$")


def test_expired_session_is_rejected() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    fixed_now = datetime(2099, 5, 1, 12, 0)
    auth_service = AuthService(repo, session_ttl_minutes=-1, now_provider=lambda: fixed_now)

    token, _ = auth_service.login("student001", "pass123")

    with pytest.raises(AppError) as exc_info:
        auth_service.get_current_user(token)

    assert exc_info.value.status_code == 401
    assert token.count(".") == 2


def test_tampered_jwt_is_rejected() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    auth_service = AuthService(repo, jwt_secret="test-secret", now_provider=lambda: datetime(2099, 5, 1, 12, 0))

    token, _ = auth_service.login("student001", "pass123")
    header, payload, signature = token.split(".")
    tampered_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
    tampered = ".".join([header, payload, tampered_signature])

    with pytest.raises(AppError) as exc_info:
        auth_service.get_current_user(tampered)

    assert exc_info.value.status_code == 401


def test_sqlalchemy_repository_unique_slot_constraint_protects_conflict(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite:///{tmp_path / 'conflict.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    service = ReservationService(repo)

    first = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )
    assert first.id == 1

    monkeypatch.setattr(repo, "has_reservation_overlap", lambda *args, **kwargs: False)
    monkeypatch.setattr(service, "_has_conflicting_student_reservation", lambda *args, **kwargs: False)

    with pytest.raises(AppError) as exc_info:
        service.create_reservation(
            student_id=2,
            seat_id=101,
            start_at=datetime(2099, 5, 1, 18, 0),
            end_at=datetime(2099, 5, 1, 20, 0),
        )

    assert exc_info.value.status_code == 409
