#!/usr/bin/env python3
"""初始化测试数据脚本"""
from __future__ import annotations

import sys
from datetime import time
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.infrastructure.persistence.sqlalchemy_repository import (
    Base,
    OpeningRuleModel,
    SeatModel,
    StudyRoomModel,
    SystemParameterModel,
    UserModel,
)
from app.domain import ENABLED
from app.infrastructure.security.jwt import hash_password


def init_test_data(database_url: str = "sqlite:///./seat_reservation.db"):
    """初始化测试数据"""
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        # 1. 创建用户（如果不存在）
        existing_users = db.query(UserModel).count()
        if existing_users < 10:
            print("创建测试用户...")
            test_users = [
                UserModel(
                    id=1001 + i,
                    username=f"student{1001 + i}",
                    password=hash_password("123456"),
                    department_id=1,
                    roles="student",
                    real_name=f"学生{i+1}",
                    user_type="STUDENT",
                    status=ENABLED,
                )
                for i in range(20)
            ]
            db.add_all(test_users)
            print(f"  ✓ 创建了 {len(test_users)} 个学生用户")

        # 2. 创建自习室
        existing_rooms = db.query(StudyRoomModel).count()
        if existing_rooms < 5:
            print("创建自习室...")
            rooms = [
                StudyRoomModel(
                    id=100,
                    name="图书馆一楼自习室",
                    campus="主校区",
                    building="图书馆",
                    room_no="1F",
                    open_scope="ALL",
                    status=ENABLED,
                ),
                StudyRoomModel(
                    id=101,
                    name="图书馆二楼自习室",
                    campus="主校区",
                    building="图书馆",
                    room_no="2F",
                    open_scope="ALL",
                    status=ENABLED,
                ),
                StudyRoomModel(
                    id=102,
                    name="图书馆三楼自习室",
                    campus="主校区",
                    building="图书馆",
                    room_no="3F",
                    open_scope="ALL",
                    status=ENABLED,
                ),
                StudyRoomModel(
                    id=200,
                    name="软件学院专用自习室",
                    campus="主校区",
                    building="信息楼",
                    room_no="B203",
                    open_scope="DEPARTMENT",
                    owner_department_id=1,
                    status=ENABLED,
                ),
                StudyRoomModel(
                    id=201,
                    name="计算机学院自习室",
                    campus="主校区",
                    building="信息楼",
                    room_no="B305",
                    open_scope="DEPARTMENT",
                    owner_department_id=2,
                    status=ENABLED,
                ),
            ]
            db.add_all(rooms)
            print(f"  ✓ 创建了 {len(rooms)} 个自习室")

        # 3. 创建座位
        existing_seats = db.query(SeatModel).count()
        if existing_seats < 50:
            print("创建座位...")
            seats = []

            # 图书馆一楼：30个座位
            for i in range(30):
                row = chr(65 + i // 6)  # A-E
                col = (i % 6) + 1
                seats.append(
                    SeatModel(
                        room_id=100,
                        seat_no=f"{row}-{col:02d}",
                        near_power=(i % 3 == 0),
                        near_window=(i % 6 < 2),
                        status=ENABLED,
                    )
                )

            # 图书馆二楼：40个座位
            for i in range(40):
                row = chr(65 + i // 8)  # A-E
                col = (i % 8) + 1
                seats.append(
                    SeatModel(
                        room_id=101,
                        seat_no=f"{row}-{col:02d}",
                        near_power=(i % 2 == 0),
                        near_window=(i % 8 < 2),
                        status=ENABLED,
                    )
                )

            # 图书馆三楼：50个座位
            for i in range(50):
                row = chr(65 + i // 10)  # A-E
                col = (i % 10) + 1
                seats.append(
                    SeatModel(
                        room_id=102,
                        seat_no=f"{row}-{col:02d}",
                        near_power=(i % 2 == 0),
                        near_window=(i % 10 < 3),
                        status=ENABLED,
                    )
                )

            # 软件学院：20个座位
            for i in range(20):
                row = chr(65 + i // 5)  # A-D
                col = (i % 5) + 1
                seats.append(
                    SeatModel(
                        room_id=200,
                        seat_no=f"S{row}-{col:02d}",
                        near_power=True,
                        near_window=(i % 5 == 0),
                        status=ENABLED,
                    )
                )

            # 计算机学院：20个座位
            for i in range(20):
                row = chr(65 + i // 5)  # A-D
                col = (i % 5) + 1
                seats.append(
                    SeatModel(
                        room_id=201,
                        seat_no=f"C{row}-{col:02d}",
                        near_power=True,
                        near_window=(i % 5 == 0),
                        status=ENABLED,
                    )
                )

            db.add_all(seats)
            print(f"  ✓ 创建了 {len(seats)} 个座位")

        # 4. 创建开放规则
        existing_rules = db.query(OpeningRuleModel).count()
        if existing_rules == 0:
            print("创建开放规则...")
            rules = [
                # 图书馆一楼：工作日 8:00-22:00
                OpeningRuleModel(
                    room_id=100,
                    day_of_week=i,
                    open_start=time(8, 0),
                    open_end=time(22, 0),
                    status=ENABLED,
                )
                for i in range(1, 6)  # 周一到周五
            ] + [
                # 图书馆一楼：周末 9:00-21:00
                OpeningRuleModel(
                    room_id=100,
                    day_of_week=i,
                    open_start=time(9, 0),
                    open_end=time(21, 0),
                    status=ENABLED,
                )
                for i in [6, 7]  # 周六周日
            ] + [
                # 图书馆二楼：全周 7:00-23:00
                OpeningRuleModel(
                    room_id=101,
                    day_of_week=i,
                    open_start=time(7, 0),
                    open_end=time(23, 0),
                    status=ENABLED,
                )
                for i in range(1, 8)
            ] + [
                # 图书馆三楼：24小时开放
                OpeningRuleModel(
                    room_id=102,
                    day_of_week=i,
                    open_start=time(0, 0),
                    open_end=time(23, 59),
                    status=ENABLED,
                )
                for i in range(1, 8)
            ] + [
                # 软件学院：工作日 8:00-20:00
                OpeningRuleModel(
                    room_id=200,
                    day_of_week=i,
                    open_start=time(8, 0),
                    open_end=time(20, 0),
                    status=ENABLED,
                )
                for i in range(1, 6)
            ] + [
                # 计算机学院：工作日 8:00-20:00
                OpeningRuleModel(
                    room_id=201,
                    day_of_week=i,
                    open_start=time(8, 0),
                    open_end=time(20, 0),
                    status=ENABLED,
                )
                for i in range(1, 6)
            ]
            db.add_all(rules)
            print(f"  ✓ 创建了 {len(rules)} 条开放规则")

        # 5. 创建系统参数
        existing_params = db.query(SystemParameterModel).count()
        if existing_params == 0:
            print("创建系统参数...")
            params = [
                SystemParameterModel(key="max_reservation_hours", value="4"),
                SystemParameterModel(key="checkin_grace_minutes", value="15"),
                SystemParameterModel(key="auto_cancel_minutes", value="15"),
                SystemParameterModel(key="violation_threshold", value="3"),
            ]
            db.add_all(params)
            print(f"  ✓ 创建了 {len(params)} 个系统参数")

        db.commit()
        print("\n✅ 测试数据初始化完成！")

        # 打印统计信息
        print("\n📊 数据统计：")
        print(f"  用户数: {db.query(UserModel).count()}")
        print(f"  自习室数: {db.query(StudyRoomModel).count()}")
        print(f"  座位数: {db.query(SeatModel).count()}")
        print(f"  开放规则数: {db.query(OpeningRuleModel).count()}")
        print(f"  系统参数数: {db.query(SystemParameterModel).count()}")

    except Exception as e:
        db.rollback()
        print(f"\n❌ 初始化失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_test_data()
