#!/usr/bin/env python3
"""
演示数据生成脚本
用于Review 2演示前准备测试数据
"""

import sys
from pathlib import Path

# 添加backend目录到Python路径
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from datetime import datetime, timedelta, time
from app.core.config import load_settings
from app.domain import User, StudyRoom, Seat, OpeningRule
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.infrastructure.security.jwt import hash_password

def seed_demo_data():
    """生成演示数据"""

    print("=== 开始生成演示数据 ===")

    # 加载配置
    settings = load_settings()
    repo = create_sqlalchemy_repository(settings.database_url)

    print("✅ 数据库连接成功")

    # 1. 创建用户
    print("\n📝 创建演示用户...")

    users = [
        User(
            id=1,
            username="student001",
            password=hash_password("student123"),
            department_id=1,
            roles=("student",),
            real_name="张三",
            user_type="STUDENT",
            status="ENABLED",
        ),
        User(
            id=2,
            username="student002",
            password=hash_password("student123"),
            department_id=1,
            roles=("student",),
            real_name="李四",
            user_type="STUDENT",
            status="ENABLED",
        ),
        User(
            id=3,
            username="student003",
            password=hash_password("student123"),
            department_id=2,
            roles=("student",),
            real_name="王五",
            user_type="STUDENT",
            status="ENABLED",
        ),
        User(
            id=101,
            username="admin001",
            password=hash_password("admin123"),
            department_id=1,
            roles=("admin",),
            real_name="管理员A",
            user_type="ADMIN",
            status="ENABLED",
        ),
        User(
            id=102,
            username="admin002",
            password=hash_password("admin123"),
            department_id=2,
            roles=("admin",),
            real_name="管理员B",
            user_type="ADMIN",
            status="ENABLED",
        ),
        User(
            id=201,
            username="sysadmin001",
            password=hash_password("sysadmin123"),
            department_id=1,
            roles=("sysadmin",),
            real_name="系统管理员",
            user_type="ADMIN",
            status="ENABLED",
        ),
    ]

    for user in users:
        try:
            existing = repo.get_user_by_username(user.username)
            if not existing:
                repo.create_user(
                    username=user.username,
                    password=user.password,  # 已经是哈希后的密码
                    department_id=user.department_id,
                    roles=list(user.roles),
                    real_name=user.real_name,
                    user_type=user.user_type,
                    status=user.status,
                )
                print(f"  ✅ 创建用户: {user.username} ({user.real_name})")
            else:
                print(f"  ⏭️  用户已存在: {user.username}")
        except Exception as e:
            print(f"  ❌ 创建用户失败 {user.username}: {e}")

    # 2. 创建自习室
    print("\n🏢 创建自习室...")

    rooms = [
        {
            "name": "图书馆自习室A",
            "campus": "主校区",
            "building": "图书馆",
            "room_no": "301",
            "open_scope": "ALL",
            "open_start": time(8, 0),
            "open_end": time(22, 0),
        },
        {
            "name": "图书馆自习室B",
            "campus": "主校区",
            "building": "图书馆",
            "room_no": "302",
            "open_scope": "ALL",
            "open_start": time(8, 0),
            "open_end": time(22, 0),
        },
        {
            "name": "教学楼自习室",
            "campus": "主校区",
            "building": "教学楼A",
            "room_no": "201",
            "open_scope": "ALL",
            "open_start": time(7, 0),
            "open_end": time(21, 0),
        },
        {
            "name": "计算机学院专用自习室",
            "campus": "主校区",
            "building": "计算机楼",
            "room_no": "401",
            "open_scope": "DEPARTMENT",
            "owner_department_id": 1,
            "open_start": time(8, 0),
            "open_end": time(23, 0),
        },
    ]

    created_rooms = []
    for room_data in rooms:
        try:
            room = StudyRoom(
                id=0,
                name=room_data["name"],
                campus=room_data["campus"],
                building=room_data["building"],
                room_no=room_data["room_no"],
                open_scope=room_data["open_scope"],
                owner_department_id=room_data.get("owner_department_id"),
                status="ENABLED",
            )
            created_room = repo.create_room(room)

            # 设置开放时间
            opening_rule = OpeningRule(
                room_id=created_room.id,
                open_start=room_data["open_start"],
                open_end=room_data["open_end"],
                status="ENABLED",
            )
            repo.update_opening_rule(created_room.id, opening_rule)

            created_rooms.append(created_room)
            print(f"  ✅ 创建自习室: {room_data['name']}")
        except Exception as e:
            print(f"  ❌ 创建自习室失败 {room_data['name']}: {e}")

    # 3. 创建座位
    print("\n💺 创建座位...")

    seat_count = 0
    for room in created_rooms:
        # 每个自习室创建20个座位
        for i in range(1, 21):
            try:
                seat = Seat(
                    id=0,
                    room_id=room.id,
                    seat_no=f"A{i:02d}",
                    near_power=(i % 3 == 0),  # 每3个座位有一个靠近电源
                    near_window=(i <= 5),  # 前5个座位靠窗
                    status="ENABLED",
                )
                repo.create_seat(seat)
                seat_count += 1
            except Exception as e:
                print(f"  ❌ 创建座位失败 {room.name}-A{i:02d}: {e}")

    print(f"  ✅ 共创建 {seat_count} 个座位")

    # 4. 创建一些历史预约（用于演示）
    print("\n📅 创建历史预约记录...")

    from app.modules.reservation.service import ReservationService
    from app.core.container import ServiceContainer

    container = ServiceContainer(repo, settings)
    reservation_service = container.reservation_service

    # 为student001创建一些历史预约
    yesterday = datetime.now() - timedelta(days=1)
    try:
        # 昨天的预约（已完成）
        reservation_service.create_reservation(
            student_id=1,
            seat_id=1,
            start_at=yesterday.replace(hour=18, minute=0, second=0, microsecond=0),
            end_at=yesterday.replace(hour=20, minute=0, second=0, microsecond=0),
        )
        print("  ✅ 创建历史预约记录")
    except Exception as e:
        print(f"  ⏭️  历史预约创建失败（可能已存在）: {e}")

    print("\n=== 演示数据生成完成 ===")
    print("\n📋 演示账号信息：")
    print("┌─────────────┬──────────────┬──────────────┬────────────┐")
    print("│ 角色        │ 用户名       │ 密码         │ 说明       │")
    print("├─────────────┼──────────────┼──────────────┼────────────┤")
    print("│ 学生        │ student001   │ student123   │ 张三       │")
    print("│ 学生        │ student002   │ student123   │ 李四       │")
    print("│ 学生        │ student003   │ student123   │ 王五       │")
    print("│ 管理员      │ admin001     │ admin123     │ 管理员A    │")
    print("│ 管理员      │ admin002     │ admin123     │ 管理员B    │")
    print("│ 系统管理员  │ sysadmin001  │ sysadmin123  │ 系统管理员 │")
    print("└─────────────┴──────────────┴──────────────┴────────────┘")

    print("\n📊 数据统计：")
    print(f"  - 用户数量: {len(users)}")
    print(f"  - 自习室数量: {len(created_rooms)}")
    print(f"  - 座位数量: {seat_count}")

    print("\n✅ 演示环境准备完成！")
    print("💡 提示：运行 'make backend' 和 'make frontend' 启动服务")

if __name__ == "__main__":
    try:
        seed_demo_data()
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
