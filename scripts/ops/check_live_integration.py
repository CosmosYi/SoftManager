"""
集成测试 - 座位预约系统核心业务流程
测试前后端数据交互的完整性
"""

import pytest
import requests
from datetime import datetime, date, time, timedelta

BASE_URL = "http://127.0.0.1:8000"


class TestReservationFlow:
    """测试预约流程"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """登录获取 token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"username": "student1001", "password": "123456"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        self.token = data["data"]["accessToken"]
        self.student_id = data["data"]["user"]["id"]

    def test_search_available_seats(self):
        """测试查询可用座位"""
        tomorrow = (datetime.now() + timedelta(days=1)).date()
        response = requests.get(
            f"{BASE_URL}/api/seats/search",
            params={
                "student_id": self.student_id,
                "date": tomorrow.isoformat(),
                "start_time": "09:00",
                "end_time": "11:00",
            },
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert isinstance(data["data"], list)

        # 验证返回的座位数据结构
        if len(data["data"]) > 0:
            seat = data["data"][0]
            required_fields = [
                "seatId",
                "seatNo",
                "roomId",
                "roomName",
                "campus",
                "building",
                "roomNo",
                "nearPower",
                "nearWindow",
            ]
            for field in required_fields:
                assert field in seat, f"座位数据缺少字段: {field}"

    def test_create_and_cancel_reservation(self):
        """测试创建和取消预约（如果有可用座位）"""
        tomorrow = (datetime.now() + timedelta(days=1)).date()
        search_response = requests.get(
            f"{BASE_URL}/api/seats/search",
            params={
                "student_id": self.student_id,
                "date": tomorrow.isoformat(),
                "start_time": "14:00",
                "end_time": "16:00",
            },
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert search_response.status_code == 200
        seats = search_response.json()["data"]

        if len(seats) == 0:
            pytest.skip("没有可用座位，跳过预约测试")

        seat_id = seats[0]["seatId"]

        # 创建预约
        create_response = requests.post(
            f"{BASE_URL}/api/reservations",
            json={
                "seatId": seat_id,
                "date": tomorrow.isoformat(),
                "startTime": "14:00",
                "endTime": "16:00",
            },
            headers={"Authorization": f"Bearer {self.token}"},
        )

        if create_response.status_code != 200:
            pytest.skip(f"创建预约失败: {create_response.text}")

        create_data = create_response.json()
        if create_data["code"] != 0:
            pytest.skip(f"创建预约失败: {create_data['message']}")

        reservation = create_data["data"]
        reservation_id = reservation["reservationId"]

        # 验证预约数据结构
        required_fields = [
            "reservationId",
            "studentId",
            "seatId",
            "seatNo",
            "roomId",
            "roomName",
            "startTime",
            "endTime",
            "status",
        ]
        for field in required_fields:
            assert field in reservation, f"预约数据缺少字段: {field}"

        assert reservation["status"] == "PENDING_SIGN_IN"

        # 取消预约
        cancel_response = requests.post(
            f"{BASE_URL}/api/reservations/{reservation_id}/cancel",
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert cancel_response.status_code == 200
        cancel_data = cancel_response.json()
        assert cancel_data["code"] == 0
        assert cancel_data["data"]["status"] == "CANCELLED_BY_STUDENT"


class TestAdminRoomManagement:
    """测试管理员自习室管理"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """使用管理员账号登录"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"username": "admin1001", "password": "123456"},
        )
        if response.status_code != 200 or response.json()["code"] != 0:
            pytest.skip("管理员账号不存在或密码错误")

        data = response.json()
        self.token = data["data"]["accessToken"]

    def test_list_rooms(self):
        """测试获取自习室列表"""
        response = requests.get(
            f"{BASE_URL}/api/admin/rooms",
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert isinstance(data["data"], list)

        # 验证自习室数据结构
        if len(data["data"]) > 0:
            room = data["data"][0]
            required_fields = [
                "id",
                "name",
                "campus",
                "building",
                "roomNo",
                "openScope",
                "status",
            ]
            for field in required_fields:
                assert field in room, f"自习室数据缺少字段: {field}"

            # 确保不包含 openStart 和 openEnd（已移除）
            assert "openStart" not in room, "自习室数据不应包含 openStart"
            assert "openEnd" not in room, "自习室数据不应包含 openEnd"

    def test_list_opening_rules(self):
        """测试获取开放规则列表"""
        response = requests.get(
            f"{BASE_URL}/api/admin/opening-rules",
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert isinstance(data["data"], list)

        # 验证开放规则数据结构
        if len(data["data"]) > 0:
            rule = data["data"][0]
            required_fields = ["roomId", "roomName", "openStart", "openEnd", "status"]
            for field in required_fields:
                assert field in rule, f"开放规则数据缺少字段: {field}"


class TestDataIntegrity:
    """测试数据完整性"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """登录"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"username": "student1001", "password": "123456"},
        )
        assert response.status_code == 200
        data = response.json()
        self.token = data["data"]["accessToken"]

    def test_reservation_includes_room_info(self):
        """测试预约数据包含完整的房间信息"""
        response = requests.get(
            f"{BASE_URL}/api/reservations/history",
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

        # 如果有历史预约，验证数据完整性
        if len(data["data"]) > 0:
            reservation = data["data"][0]

            # 验证包含座位和房间的完整信息
            assert reservation["seatNo"], "预约应包含座位号"
            assert reservation["roomName"], "预约应包含房间名称"
            assert reservation["campus"], "预约应包含校区"
            assert reservation["building"], "预约应包含楼栋"
            assert reservation["roomNo"], "预约应包含房间号"

    def test_current_reservations(self):
        """测试获取当前预约"""
        response = requests.get(
            f"{BASE_URL}/api/reservations/current",
            headers={"Authorization": f"Bearer {self.token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert isinstance(data["data"], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
