import warnings

from fastapi.testclient import TestClient

from app.core.container import build_repository
from app.main import create_app


def test_create_app_can_use_sqlalchemy_repository(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'app.db'}"
    client = TestClient(create_app(repository_mode="sqlalchemy", database_url=database_url, auto_seed_demo_data=True))

    login = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    assert login.status_code == 200
    token = login.json()["data"]["accessToken"]

    created = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
    )
    assert created.status_code == 200

    restarted_client = TestClient(
        create_app(repository_mode="sqlalchemy", database_url=database_url, auto_seed_demo_data=False)
    )
    new_login = restarted_client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    new_token = new_login.json()["data"]["accessToken"]
    history = restarted_client.get(
        "/api/reservations/history",
        headers={"Authorization": f"Bearer {new_token}"},
    )

    assert history.status_code == 200
    assert len(history.json()["data"]) == 1


def test_build_repository_does_not_seed_sqlalchemy_by_default(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'clean.db'}"

    repo = build_repository("sqlalchemy", database_url)

    assert repo.get_user_by_username("student001") is None


def test_create_app_does_not_emit_on_event_deprecation_warning() -> None:
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        create_app(repository_mode="memory", enable_scheduler=True)

    assert not any("on_event is deprecated" in str(item.message) for item in captured)
