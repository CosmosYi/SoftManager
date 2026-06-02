from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import create_app


def make_client() -> TestClient:
    return TestClient(create_app(repository_mode="memory", enable_scheduler=False))


def login(client: TestClient, username: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["data"]["accessToken"]


def future_date(days: int = 1) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def test_search_seats_api_returns_available_seats() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.get(
        "/api/seats/search",
        params={
            "date": "2026-06-02",
            "start_time": "18:00",
            "end_time": "20:00",
            "near_power": True,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"][0]["seatNo"] == "A-01"


def test_search_seats_api_filters_by_campus_and_room() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.get(
        "/api/seats/search",
        params={
            "date": "2026-06-02",
            "start_time": "18:00",
            "end_time": "20:00",
            "campus": "主校区",
            "room_id": 20,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [item["seatNo"] for item in response.json()["data"]] == ["S-01"]


def test_create_reservation_api_rejects_conflict() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    payload = {
        "seatId": 101,
        "date": "2026-06-02",
        "startTime": "18:00",
        "endTime": "20:00",
    }

    first = client.post("/api/reservations", json=payload, headers={"Authorization": f"Bearer {token}"})
    second = client.post("/api/reservations", json=payload, headers={"Authorization": f"Bearer {token}"})

    assert first.status_code == 200
    assert first.json()["code"] == 0
    assert second.status_code == 409
    assert second.json()["code"] == 409


def test_create_reservation_api_rejects_past_time_range() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2020-05-01",
            "startTime": "17:30",
            "endTime": "20:00",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "不能预约已经开始或过去的时间段"


def test_create_reservation_api_rejects_more_than_one_day_in_advance() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": future_date(2),
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "最多只能提前一天预约"


def test_search_seats_api_requires_authentication() -> None:
    client = make_client()

    response = client.get(
        "/api/seats/search",
        params={
            "date": "2026-06-02",
            "start_time": "18:00",
            "end_time": "20:00",
        },
    )

    assert response.status_code == 401
    assert response.json()["code"] == 401


def test_create_reservation_api_requires_authentication() -> None:
    client = make_client()

    response = client.post(
        "/api/reservations",
        json={
            "studentId": 1,
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
    )

    assert response.status_code == 401
    assert response.json()["code"] == 401


def test_create_reservation_api_ignores_spoofed_student_id() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.post(
        "/api/reservations",
        json={
            "studentId": 2,
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["studentId"] == 1


def test_login_and_me_api_returns_current_user() -> None:
    client = make_client()

    token = login(client, "student001", "pass123")
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["username"] == "student001"
    assert "student" in body["data"]["roles"]


def test_current_reservation_and_cancel_flow() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {token}"}

    create_payload = {
        "seatId": 101,
        "date": "2026-06-02",
        "startTime": "18:00",
        "endTime": "20:00",
    }

    created = client.post("/api/reservations", json=create_payload, headers=headers)
    assert created.status_code == 200
    reservation_id = created.json()["data"]["reservationId"]

    current = client.get("/api/reservations/current", headers=headers)
    assert current.status_code == 200
    assert len(current.json()["data"]) == 1

    cancelled = client.post(f"/api/reservations/{reservation_id}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "CANCELLED_BY_STUDENT"


def test_reservation_history_includes_cancelled_records() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=headers,
    )
    reservation_id = created.json()["data"]["reservationId"]
    client.post(f"/api/reservations/{reservation_id}/cancel", headers=headers)

    history = client.get("/api/reservations/history", headers=headers)

    assert history.status_code == 200
    assert history.json()["data"][0]["status"] == "CANCELLED_BY_STUDENT"


def test_admin_room_endpoints_require_admin_permission() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")

    forbidden = client.get(
        "/api/admin/rooms",
        headers={"Authorization": f"Bearer {student_token}"},
    )

    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == 403


def test_admin_can_create_room_and_seat() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    room_response = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 C301",
            "campus": "主校区",
            "building": "教学楼C",
            "roomNo": "301",
            "openScope": "ALL",
        },
        headers=headers,
    )
    assert room_response.status_code == 200
    room_id = room_response.json()["data"]["id"]

    seat_response = client.post(
        "/api/admin/seats",
        json={
            "roomId": room_id,
            "seatNo": "C-01",
            "nearPower": True,
            "nearWindow": False,
        },
        headers=headers,
    )
    assert seat_response.status_code == 200
    assert seat_response.json()["data"]["seatNo"] == "C-01"


def test_admin_can_update_room_and_seat() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 E201",
            "campus": "主校区",
            "building": "教学楼E",
            "roomNo": "201",
            "openScope": "ALL",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]

    updated_room = client.put(
        f"/api/admin/rooms/{room_id}",
        json={
            "name": "教学楼 E202",
            "campus": "主校区",
            "building": "教学楼E",
            "roomNo": "202",
            "openScope": "ALL",
        },
        headers=headers,
    )
    assert updated_room.status_code == 200
    assert updated_room.json()["data"]["roomNo"] == "202"

    created_seat = client.post(
        "/api/admin/seats",
        json={
            "roomId": room_id,
            "seatNo": "E-01",
            "nearPower": False,
            "nearWindow": False,
        },
        headers=headers,
    )
    seat_id = created_seat.json()["data"]["id"]

    updated_seat = client.put(
        f"/api/admin/seats/{seat_id}",
        json={
            "roomId": room_id,
            "seatNo": "E-02",
            "nearPower": True,
            "nearWindow": True,
        },
        headers=headers,
    )
    assert updated_seat.status_code == 200
    assert updated_seat.json()["data"]["seatNo"] == "E-02"
    assert updated_seat.json()["data"]["nearPower"] is True


def test_admin_can_manage_room_opening_rule_and_status() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    student_token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "测试自习室",
            "campus": "主校区",
            "building": "教学楼F",
            "roomNo": "302",
            "openScope": "ALL",
            "openStart": "08:00",
            "openEnd": "21:00",
            "status": "ENABLED",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]
    client.post(
        "/api/admin/seats",
        json={
            "roomId": room_id,
            "seatNo": "F-01",
            "nearPower": False,
            "nearWindow": False,
            "status": "ENABLED",
        },
        headers=headers,
    )

    updated_room = client.put(
        f"/api/admin/rooms/{room_id}",
        json={
            "name": "测试自习室",
            "campus": "主校区",
            "building": "教学楼F",
            "roomNo": "302",
            "openScope": "ALL",
            "openStart": "09:00",
            "openEnd": "20:00",
            "status": "DISABLED",
        },
        headers=headers,
    )

    assert updated_room.status_code == 200
    assert updated_room.json()["data"]["status"] == "DISABLED"
    assert updated_room.json()["data"]["openStart"] == "09:00:00"
    assert updated_room.json()["data"]["openEnd"] == "20:00:00"

    seats = client.get(
        "/api/seats/search",
        params={
            "date": "2026-06-02",
            "start_time": "18:00",
            "end_time": "19:00",
        },
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert room_id not in {item["roomId"] for item in seats.json()["data"]}


def test_admin_can_disable_seat_and_disabled_seat_is_not_searchable() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    student_token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 G401",
            "campus": "主校区",
            "building": "教学楼G",
            "roomNo": "401",
            "openScope": "ALL",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]
    created_seat = client.post(
        "/api/admin/seats",
        json={
            "roomId": room_id,
            "seatNo": "G-01",
            "nearPower": True,
            "nearWindow": True,
            "status": "ENABLED",
        },
        headers=headers,
    )
    seat_id = created_seat.json()["data"]["id"]

    disabled = client.put(
        f"/api/admin/seats/{seat_id}",
        json={
            "roomId": room_id,
            "seatNo": "G-01",
            "nearPower": True,
            "nearWindow": True,
            "status": "DISABLED",
        },
        headers=headers,
    )
    assert disabled.status_code == 200
    assert disabled.json()["data"]["status"] == "DISABLED"

    seats = client.get(
        "/api/seats/search",
        params={
            "date": "2026-06-02",
            "start_time": "18:00",
            "end_time": "20:00",
            "near_power": True,
            "near_window": True,
        },
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert all(item["seatId"] != seat_id for item in seats.json()["data"])


def test_admin_can_change_room_lifecycle_status() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 L401",
            "campus": "主校区",
            "building": "教学楼L",
            "roomNo": "401",
            "openScope": "ALL",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]

    retired = client.post(
        f"/api/admin/rooms/{room_id}/status",
        json={"status": "RETIRED"},
        headers=headers,
    )
    restored = client.post(
        f"/api/admin/rooms/{room_id}/status",
        json={"status": "ENABLED"},
        headers=headers,
    )

    assert retired.status_code == 200
    assert retired.json()["data"]["status"] == "RETIRED"
    assert restored.status_code == 200
    assert restored.json()["data"]["status"] == "ENABLED"


def test_admin_can_change_seat_lifecycle_status() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 M402",
            "campus": "主校区",
            "building": "教学楼M",
            "roomNo": "402",
            "openScope": "ALL",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]
    created_seat = client.post(
        "/api/admin/seats",
        json={
            "roomId": room_id,
            "seatNo": "M-01",
            "nearPower": False,
            "nearWindow": False,
        },
        headers=headers,
    )
    seat_id = created_seat.json()["data"]["id"]

    retired = client.post(
        f"/api/admin/seats/{seat_id}/status",
        json={"status": "RETIRED"},
        headers=headers,
    )
    enabled = client.post(
        f"/api/admin/seats/{seat_id}/status",
        json={"status": "ENABLED"},
        headers=headers,
    )

    assert retired.status_code == 200
    assert retired.json()["data"]["status"] == "RETIRED"
    assert enabled.status_code == 200
    assert enabled.json()["data"]["status"] == "ENABLED"


def test_admin_can_list_reservations_with_sign_in_status() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")

    client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers={"Authorization": f"Bearer {student_token}"},
    )

    response = client.get("/api/admin/reservations", headers={"Authorization": f"Bearer {admin_token}"})

    assert response.status_code == 200
    row = response.json()["data"][0]
    assert row["studentId"] == 1
    assert row["studentName"] == "学生甲"
    assert row["status"] == "PENDING_SIGN_IN"


def test_admin_reservations_support_pagination() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}
    reservation_date = future_date()

    for seat_id, start_time, end_time in [
        (101, "09:00", "10:00"),
        (102, "10:00", "11:00"),
        (101, "11:00", "12:00"),
    ]:
        created = client.post(
            "/api/admin/reservations",
            json={
                "studentId": 1,
                "seatId": seat_id,
                "date": reservation_date,
                "startTime": start_time,
                "endTime": end_time,
            },
            headers=headers,
        )
        assert created.status_code == 200

    response = client.get(
        "/api/admin/reservations",
        params={"page": 1, "page_size": 2},
        headers=headers,
    )

    assert response.status_code == 200
    page = response.json()["data"]
    assert len(page["items"]) == 2
    assert page["total"] == 3
    assert page["page"] == 1
    assert page["page_size"] == 2
    assert page["total_pages"] == 2
    assert page["has_next"] is True


def test_admin_can_create_and_cancel_reservation_for_student() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created = client.post(
        "/api/admin/reservations",
        json={
            "studentId": 2,
            "seatId": 102,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=headers,
    )

    assert created.status_code == 200
    reservation_id = created.json()["data"]["reservationId"]
    assert created.json()["data"]["studentId"] == 2

    cancelled = client.post(f"/api/admin/reservations/{reservation_id}/cancel", headers=headers)

    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "CANCELLED_BY_ADMIN"


def test_admin_can_list_and_update_opening_rules() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    list_response = client.get("/api/admin/opening-rules", headers=headers)
    assert list_response.status_code == 200
    assert any(item["roomId"] == 10 for item in list_response.json()["data"])

    updated = client.put(
        "/api/admin/opening-rules/10",
        json={
            "openStart": "08:30",
            "openEnd": "21:30",
            "status": "ENABLED",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["roomId"] == 10
    assert updated.json()["data"]["openStart"] == "08:30:00"
    assert updated.json()["data"]["openEnd"] == "21:30:00"


def test_sysadmin_can_manage_system_parameters() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    sysadmin_token = login(client, "sysadmin", "admin123")

    forbidden = client.get(
        "/api/admin/parameters",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert forbidden.status_code == 403

    listed = client.get(
        "/api/admin/parameters",
        headers={"Authorization": f"Bearer {sysadmin_token}"},
    )
    assert listed.status_code == 200
    assert "max_reservation_hours" in listed.json()["data"]

    updated = client.put(
        "/api/admin/parameters/max_reservation_hours",
        json={"value": "6"},
        headers={"Authorization": f"Bearer {sysadmin_token}"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["value"] == "6"


def test_sign_in_and_violation_api_flow() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    reservation = client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=student_headers,
    ).json()["data"]
    code = client.post(
        "/api/admin/sign-codes",
        json={"roomId": 10, "date": "2026-06-02"},
        headers=admin_headers,
    ).json()["data"]["code"]

    signed = client.post(
        f"/api/reservations/{reservation['reservationId']}/sign-in",
        json={"code": code, "now": "2026-06-02T17:50:00"},
        headers=student_headers,
    )

    assert signed.status_code == 200
    assert signed.json()["data"]["status"] == "SIGNED_IN"


def test_system_time_api_returns_current_time_snapshot() -> None:
    client = make_client()

    response = client.get("/api/system/time")

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["timezone"] == "Asia/Shanghai"
    assert isinstance(payload["currentTime"], str)


def test_stats_dashboard_includes_sign_in_rate() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    reservation = client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=student_headers,
    ).json()["data"]
    code = client.post(
        "/api/admin/sign-codes",
        json={"roomId": 10, "date": "2026-06-02"},
        headers=admin_headers,
    ).json()["data"]["code"]
    client.post(
        f"/api/reservations/{reservation['reservationId']}/sign-in",
        json={"code": code, "now": "2026-06-02T17:50:00"},
        headers=student_headers,
    )

    response = client.get("/api/stats/dashboard", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["data"]["signInRate"] == 100.0


def test_auto_cancel_api_creates_violation_records() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=student_headers,
    )

    cancelled = client.post(
        "/api/admin/tasks/auto-cancel",
        json={"now": "2026-06-02T18:16:00"},
        headers=admin_headers,
    )
    violations = client.get("/api/admin/violations", headers=admin_headers)

    assert cancelled.status_code == 200
    assert len(cancelled.json()["data"]) == 1
    assert violations.status_code == 200
    assert len(violations.json()["data"]) == 1


def test_admin_violations_support_pagination() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    reservation_date = future_date()

    for seat_id in [101, 102]:
        created = client.post(
            "/api/reservations",
            json={
                "seatId": seat_id,
                "date": reservation_date,
                "startTime": "18:00",
                "endTime": "20:00",
            },
            headers=student_headers,
        )
        assert created.status_code == 200

    cancelled = client.post(
        "/api/admin/tasks/auto-cancel",
        json={"now": f"{reservation_date}T18:16:00"},
        headers=admin_headers,
    )
    assert cancelled.status_code == 200

    response = client.get(
        "/api/admin/violations",
        params={"page": 1, "page_size": 1},
        headers=admin_headers,
    )

    assert response.status_code == 200
    page = response.json()["data"]
    assert len(page["items"]) == 1
    assert page["total"] == 2
    assert page["page_size"] == 1
    assert page["has_next"] is True


def test_notification_api_generates_and_lists_reminders() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=student_headers,
    )

    generated = client.post(
        "/api/admin/tasks/reminders",
        json={"now": "2026-06-02T17:45:00"},
        headers=admin_headers,
    )
    notifications = client.get("/api/notifications", headers=student_headers)

    assert generated.status_code == 200
    assert generated.json()["data"][0]["type"] == "BEFORE_REMIND"
    assert notifications.status_code == 200
    assert notifications.json()["data"][0]["type"] == "BEFORE_REMIND"


def test_admin_can_list_all_notifications() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    client.post(
        "/api/reservations",
        json={
            "seatId": 101,
            "date": "2026-06-02",
            "startTime": "18:00",
            "endTime": "20:00",
        },
        headers=student_headers,
    )
    client.post(
        "/api/admin/tasks/reminders",
        json={"now": "2026-06-02T18:10:00"},
        headers=admin_headers,
    )

    listed = client.get("/api/admin/notifications", headers=admin_headers)
    filtered = client.get("/api/admin/notifications?type=LATE_REMIND", headers=admin_headers)

    assert listed.status_code == 200
    assert len(listed.json()["data"]) >= 2
    assert filtered.status_code == 200
    assert all(item["type"] == "LATE_REMIND" for item in filtered.json()["data"])


def test_admin_actions_are_recorded_in_audit_logs() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_room = client.post(
        "/api/admin/rooms",
        json={
            "name": "教学楼 Z601",
            "campus": "主校区",
            "building": "教学楼Z",
            "roomNo": "601",
            "openScope": "ALL",
        },
        headers=headers,
    )
    room_id = created_room.json()["data"]["id"]
    client.post(
        f"/api/admin/rooms/{room_id}/status",
        json={"status": "DISABLED"},
        headers=headers,
    )

    logs = client.get("/api/admin/audit-logs", headers=headers)

    assert logs.status_code == 200
    actions = [item["action"] for item in logs.json()["data"]]
    assert "ROOM_CREATED" in actions
    assert "ROOM_STATUS_UPDATED" in actions


def test_admin_audit_logs_support_pagination() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    for index in range(3):
        created = client.post(
            "/api/admin/rooms",
            json={
                "name": f"分页测试自习室 {index}",
                "campus": "主校区",
                "building": "教学楼P",
                "roomNo": f"P{index}",
                "openScope": "ALL",
            },
            headers=headers,
        )
        assert created.status_code == 200

    response = client.get(
        "/api/admin/audit-logs",
        params={"page": 1, "page_size": 2},
        headers=headers,
    )

    assert response.status_code == 200
    page = response.json()["data"]
    assert len(page["items"]) == 2
    assert page["total"] == 3
    assert page["page"] == 1
    assert page["page_size"] == 2
    assert page["has_next"] is True


def test_sysadmin_can_manage_rbac_roles_and_user_roles() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    sysadmin_token = login(client, "sysadmin", "admin123")

    forbidden = client.get("/api/admin/rbac/roles", headers={"Authorization": f"Bearer {admin_token}"})
    assert forbidden.status_code == 403

    roles = client.get("/api/admin/rbac/roles", headers={"Authorization": f"Bearer {sysadmin_token}"})
    assert roles.status_code == 200
    assert any(role["code"] == "admin" for role in roles.json()["data"])

    updated = client.put(
        "/api/admin/rbac/roles/admin/permissions",
        json={"permissions": ["room:view", "seat:view"]},
        headers={"Authorization": f"Bearer {sysadmin_token}"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["permissions"] == ["room:view", "seat:view"]

    user_roles = client.put(
        "/api/admin/rbac/users/2/roles",
        json={"roles": ["student", "admin"]},
        headers={"Authorization": f"Bearer {sysadmin_token}"},
    )
    assert user_roles.status_code == 200
    assert user_roles.json()["data"]["roles"] == ["student", "admin"]


def test_sysadmin_can_list_and_update_users() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    sysadmin_token = login(client, "sysadmin", "admin123")

    forbidden = client.get("/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert forbidden.status_code == 403

    users = client.get("/api/admin/users", headers={"Authorization": f"Bearer {sysadmin_token}"})
    assert users.status_code == 200
    assert any(user["username"] == "student001" for user in users.json()["data"])

    updated = client.put(
        "/api/admin/users/2",
        json={
            "departmentId": 3,
            "status": "DISABLED",
            "realName": "学生乙-停用",
        },
        headers={"Authorization": f"Bearer {sysadmin_token}"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["departmentId"] == 3
    assert updated.json()["data"]["status"] == "DISABLED"


def test_sysadmin_can_create_user_and_reject_duplicate_username() -> None:
    client = make_client()
    sysadmin_token = login(client, "sysadmin", "admin123")
    headers = {"Authorization": f"Bearer {sysadmin_token}"}

    created = client.post(
        "/api/admin/users",
        json={
            "username": "student999",
            "password": "pass999",
            "departmentId": 9,
            "roles": ["student"],
            "realName": "测试学生",
            "userType": "STUDENT",
            "status": "ENABLED",
        },
        headers=headers,
    )
    assert created.status_code == 200
    assert created.json()["data"]["username"] == "student999"
    assert created.json()["data"]["realName"] == "测试学生"

    login_response = client.post(
        "/api/auth/login",
        json={"username": "student999", "password": "pass999"},
    )
    assert login_response.status_code == 200

    duplicate = client.post(
        "/api/admin/users",
        json={
            "username": "student999",
            "password": "pass999",
            "departmentId": 9,
            "roles": ["student"],
            "realName": "重复用户",
            "userType": "STUDENT",
            "status": "ENABLED",
        },
        headers=headers,
    )
    assert duplicate.status_code == 409


def test_assistant_chat_api_supports_keyword_fallback() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {student_token}"}

    response = client.post(
        "/api/assistant/chat",
        json={"message": "明天晚上还有空座吗"},
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["intent"] == "SEARCH_AVAILABLE_SEATS"
    assert body["parser"] in {"rule", "llm"}
    assert len(body["seats"]) >= 1


def test_agent_auto_reserve_api_supports_preview_and_confirm_flow() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {student_token}"}

    preview = client.post(
        "/api/assistant/agent-reserve",
        json={
            "message": "帮我明天晚上约一个有插座的靠窗座位",
            "autoConfirm": False,
        },
        headers=headers,
    )

    assert preview.status_code == 200
    body = preview.json()["data"]
    assert body["confirmationRequired"] is True
    assert body["recommendedSeat"]["nearPower"] is True

    confirmed = client.post(
        "/api/assistant/agent-reserve/confirm",
        json=body["confirmationPayload"],
        headers=headers,
    )

    assert confirmed.status_code == 200
    confirmed_body = confirmed.json()["data"]
    assert confirmed_body["status"] == "PENDING_SIGN_IN"


def test_agent_auto_reserve_api_can_auto_confirm_when_enabled() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    headers = {"Authorization": f"Bearer {student_token}"}

    response = client.post(
        "/api/assistant/agent-reserve",
        json={
            "message": "帮我明天晚上约一个有插座的靠窗座位",
            "autoConfirm": True,
        },
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["autoConfirmed"] is True
    assert body["parser"] in {"rule", "llm"}
    assert body["reservation"]["status"] == "PENDING_SIGN_IN"
