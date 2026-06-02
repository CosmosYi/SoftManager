"""集成测试 - 完整预约流程"""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.app_factory import create_app


@pytest.fixture
def client():
    app = create_app(repository_mode="sqlalchemy", database_url="sqlite:///:memory:", auto_seed_demo_data=True)
    return TestClient(app)


@pytest.fixture
def student_token(client):
    response = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    return response.json()["data"]["accessToken"]


def future_date(days: int = 1) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def test_complete_reservation_flow(client, student_token):
    """测试完整预约流程：查询 -> 预约 -> 签到 -> 取消"""
    headers = {"Authorization": f"Bearer {student_token}"}
    reservation_date = future_date()

    # 1. 查询可用座位
    response = client.get(
        "/api/seats/search",
        params={
            "date": reservation_date,
            "start_time": "18:00",
            "end_time": "20:00",
            "near_power": True,
        },
        headers=headers,
    )
    assert response.status_code == 200
    seats = response.json()["data"]
    assert len(seats) > 0
    seat_id = seats[0]["seatId"]

    # 2. 创建预约
    response = client.post(
        "/api/reservations",
        json={
            "seat_id": seat_id,
            "date": reservation_date,
            "start_time": "18:00",
            "end_time": "20:00",
        },
        headers=headers,
    )
    assert response.status_code == 200
    reservation_id = response.json()["data"]["reservationId"]
    assert response.json()["data"]["status"] == "PENDING_SIGN_IN"

    # 3. 查看当前预约
    response = client.get("/api/reservations/current", headers=headers)
    assert response.status_code == 200
    current = response.json()["data"]
    assert len(current) == 1
    assert current[0]["reservationId"] == reservation_id

    # 4. 生成签到码
    admin_response = client.post("/api/auth/login", json={"username": "admin001", "password": "admin123"})
    admin_token = admin_response.json()["data"]["accessToken"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    response = client.post(
        "/api/admin/sign-codes",
        json={"room_id": 10, "sign_date": reservation_date},
        headers=admin_headers,
    )
    assert response.status_code == 200
    sign_code = response.json()["data"]["code"]

    # 5. 签到
    response = client.post(
        f"/api/reservations/{reservation_id}/sign-in",
        json={"code": sign_code, "now": f"{reservation_date}T18:00:00"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "SIGNED_IN"

    # 6. 查看历史预约
    response = client.get("/api/reservations/history", headers=headers)
    assert response.status_code == 200
    history = response.json()["data"]
    assert len(history) == 1
    assert history[0]["status"] == "SIGNED_IN"


def test_reservation_conflict_prevention(client, student_token):
    """测试预约冲突防止"""
    headers = {"Authorization": f"Bearer {student_token}"}
    reservation_date = future_date()

    # 创建第一个预约
    response = client.post(
        "/api/reservations",
        json={
            "seat_id": 101,
            "date": reservation_date,
            "start_time": "18:00",
            "end_time": "20:00",
        },
        headers=headers,
    )
    assert response.status_code == 200

    # 尝试创建冲突预约
    response = client.post(
        "/api/reservations",
        json={
            "seat_id": 101,
            "date": reservation_date,
            "start_time": "19:00",
            "end_time": "21:00",
        },
        headers=headers,
    )
    assert response.status_code == 409
    assert "已被预约" in response.json()["message"]


def test_auto_cancel_and_violation_flow(client):
    """测试自动取消和违约流程"""
    # 学生登录并预约
    student_response = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    student_token = student_response.json()["data"]["accessToken"]
    student_headers = {"Authorization": f"Bearer {student_token}"}
    reservation_date = future_date()

    response = client.post(
        "/api/reservations",
        json={
            "seat_id": 102,
            "date": reservation_date,
            "start_time": "18:00",
            "end_time": "20:00",
        },
        headers=student_headers,
    )
    assert response.status_code == 200
    reservation_id = response.json()["data"]["reservationId"]

    # 管理员触发自动取消（超过签到时间）
    admin_response = client.post("/api/auth/login", json={"username": "admin001", "password": "admin123"})
    admin_token = admin_response.json()["data"]["accessToken"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    response = client.post(
        "/api/admin/tasks/auto-cancel",
        json={"now": f"{reservation_date}T18:20:00"},  # 超过 15 分钟
        headers=admin_headers,
    )
    assert response.status_code == 200
    cancelled = response.json()["data"]
    assert len(cancelled) == 1
    assert cancelled[0]["status"] == "NO_SHOW_CANCELLED"

    # 查看违约记录
    response = client.get("/api/admin/violations", headers=admin_headers)
    assert response.status_code == 200
    violations = response.json()["data"]
    assert len(violations) == 1
    assert violations[0]["reservationId"] == reservation_id
    assert violations[0]["violationType"] == "NO_SHOW"


def test_notification_generation(client):
    """测试通知生成"""
    # 学生预约
    student_response = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    student_token = student_response.json()["data"]["accessToken"]
    student_headers = {"Authorization": f"Bearer {student_token}"}
    reservation_date = future_date()

    client.post(
        "/api/reservations",
        json={
            "seat_id": 101,
            "date": reservation_date,
            "start_time": "18:00",
            "end_time": "20:00",
        },
        headers=student_headers,
    )

    # 管理员生成提醒
    admin_response = client.post("/api/auth/login", json={"username": "admin001", "password": "admin123"})
    admin_token = admin_response.json()["data"]["accessToken"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 预约前 15 分钟提醒
    response = client.post(
        "/api/admin/tasks/reminders",
        json={"now": f"{reservation_date}T17:45:00"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    notifications = response.json()["data"]
    assert len(notifications) >= 1
    assert any(n["type"] == "BEFORE_REMIND" for n in notifications)

    # 学生查看通知
    response = client.get("/api/notifications", headers=student_headers)
    assert response.status_code == 200
    student_notifications = response.json()["data"]
    assert len(student_notifications) >= 1


def test_rbac_permission_enforcement(client):
    """测试 RBAC 权限强制执行"""
    # 学生登录
    student_response = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    student_token = student_response.json()["data"]["accessToken"]
    student_headers = {"Authorization": f"Bearer {student_token}"}

    # 学生尝试访问管理接口
    response = client.get("/api/admin/rooms", headers=student_headers)
    assert response.status_code == 403

    # 普通管理员登录
    admin_response = client.post("/api/auth/login", json={"username": "admin001", "password": "admin123"})
    admin_token = admin_response.json()["data"]["accessToken"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 普通管理员可以访问自习室管理
    response = client.get("/api/admin/rooms", headers=admin_headers)
    assert response.status_code == 200

    # 普通管理员不能访问 RBAC 管理
    response = client.get("/api/admin/rbac/roles", headers=admin_headers)
    assert response.status_code == 403

    # 系统管理员登录
    sysadmin_response = client.post("/api/auth/login", json={"username": "sysadmin", "password": "admin123"})
    sysadmin_token = sysadmin_response.json()["data"]["accessToken"]
    sysadmin_headers = {"Authorization": f"Bearer {sysadmin_token}"}

    # 系统管理员可以访问所有接口
    response = client.get("/api/admin/rbac/roles", headers=sysadmin_headers)
    assert response.status_code == 200
