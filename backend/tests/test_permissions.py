"""权限校验测试"""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.core.app_factory import create_app


@pytest.fixture
def client():
    app = create_app(repository_mode="memory")
    return TestClient(app)


@pytest.fixture
def student_token(client):
    """学生账号 token"""
    response = client.post("/api/auth/login", json={"username": "student001", "password": "pass123"})
    return response.json()["data"]["accessToken"]


@pytest.fixture
def admin_token(client):
    """普通管理员 token"""
    response = client.post("/api/auth/login", json={"username": "admin001", "password": "admin123"})
    return response.json()["data"]["accessToken"]


@pytest.fixture
def sysadmin_token(client):
    """系统管理员 token"""
    response = client.post("/api/auth/login", json={"username": "sysadmin", "password": "admin123"})
    return response.json()["data"]["accessToken"]


def test_student_cannot_access_admin_endpoints(client, student_token):
    """学生不能访问管理接口"""
    headers = {"Authorization": f"Bearer {student_token}"}

    # 尝试访问自习室管理
    response = client.get("/api/admin/rooms", headers=headers)
    assert response.status_code == 403
    assert "无权限" in response.json()["message"]

    # 尝试创建自习室
    response = client.post(
        "/api/admin/rooms",
        headers=headers,
        json={
            "name": "测试自习室",
            "campus": "主校区",
            "building": "图书馆",
            "room_no": "401",
            "open_scope": "ALL",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 403


def test_admin_cannot_access_rbac_endpoints(client, admin_token):
    """普通管理员不能访问 RBAC 管理接口"""
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 尝试访问角色管理
    response = client.get("/api/admin/rbac/roles", headers=headers)
    assert response.status_code == 403

    # 尝试修改用户角色
    response = client.put(
        "/api/admin/rbac/users/1/roles",
        headers=headers,
        json={"roles": ["admin"]},
    )
    assert response.status_code == 403


def test_sysadmin_can_access_all_endpoints(client, sysadmin_token):
    """系统管理员可以访问所有接口"""
    headers = {"Authorization": f"Bearer {sysadmin_token}"}

    # 访问自习室管理
    response = client.get("/api/admin/rooms", headers=headers)
    assert response.status_code == 200

    # 访问 RBAC 管理
    response = client.get("/api/admin/rbac/roles", headers=headers)
    assert response.status_code == 200

    # 访问系统参数
    response = client.get("/api/admin/parameters", headers=headers)
    assert response.status_code == 200


def test_no_token_returns_401(client):
    """无 token 返回 401"""
    response = client.get("/api/admin/rooms")
    assert response.status_code == 401


def test_invalid_token_returns_401(client):
    """无效 token 返回 401"""
    headers = {"Authorization": "Bearer invalid_token_12345"}
    response = client.get("/api/admin/rooms", headers=headers)
    assert response.status_code == 401


def test_student_can_access_own_reservations(client, student_token):
    """学生可以访问自己的预约"""
    headers = {"Authorization": f"Bearer {student_token}"}

    response = client.get("/api/reservations/current", headers=headers)
    assert response.status_code == 200

    response = client.get("/api/reservations/history", headers=headers)
    assert response.status_code == 200


def test_permission_check_is_enforced_on_backend(client, student_token):
    """前端绕过菜单直接调用接口仍被拒绝"""
    headers = {"Authorization": f"Bearer {student_token}"}

    # 即使前端隐藏了按钮，直接调用接口仍然被拒绝
    response = client.post(
        "/api/admin/seats",
        headers=headers,
        json={
            "room_id": 10,
            "seat_no": "TEST-01",
            "near_power": True,
            "near_window": False,
            "status": "ENABLED",
        },
    )
    assert response.status_code == 403
