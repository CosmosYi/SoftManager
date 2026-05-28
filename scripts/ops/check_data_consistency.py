#!/usr/bin/env python3
"""
数据模型一致性测试
检查前后端类型定义是否匹配
"""

import json
from datetime import datetime, date, time

# 后端模型定义（从 schemas.py 提取）
backend_models = {
    "SeatSearchItem": {
        "seatId": "int",
        "seatNo": "str",
        "roomId": "int",
        "roomName": "str",
        "campus": "str",
        "building": "str",
        "roomNo": "str",
        "nearPower": "bool",
        "nearWindow": "bool",
    },
    "ReservationItem": {
        "reservationId": "int",
        "studentId": "int",
        "seatId": "int",
        "seatNo": "str",
        "roomId": "int",
        "roomName": "str",
        "campus": "str",
        "building": "str",
        "roomNo": "str",
        "startTime": "datetime",
        "endTime": "datetime",
        "status": "str",
    },
    "RoomItem": {
        "id": "int",
        "name": "str",
        "campus": "str",
        "building": "str",
        "roomNo": "str",
        "openScope": "str",
        "ownerDepartmentId": "int | None",
        "status": "str",
    },
    "SeatAdminItem": {
        "id": "int",
        "roomId": "int",
        "seatNo": "str",
        "nearPower": "bool",
        "nearWindow": "bool",
        "status": "str",
    },
    "OpeningRuleAdminItem": {
        "roomId": "int",
        "roomName": "str",
        "openStart": "time",
        "openEnd": "time",
        "status": "str",
    },
    "NotificationItem": {
        "id": "int",
        "receiverId": "int",
        "reservationId": "int",
        "type": "str",
        "title": "str",
        "content": "str",
        "status": "str",
        "createdAt": "datetime",
    },
    "ViolationItem": {
        "id": "int",
        "studentId": "int",
        "reservationId": "int",
        "violationType": "str",
        "occurredAt": "datetime",
        "description": "str",
    },
    "UserAdminItem": {
        "id": "int",
        "username": "str",
        "realName": "str",
        "departmentId": "int",
        "roles": "list[str]",
        "status": "str",
        "userType": "str",
    },
}

# 前端模型定义（从 api.ts 提取）
frontend_models = {
    "SeatSearchItem": {
        "seatId": "number",
        "seatNo": "string",
        "roomId": "number",
        "roomName": "string",
        "campus": "string",
        "building": "string",
        "roomNo": "string",
        "nearPower": "boolean",
        "nearWindow": "boolean",
    },
    "ReservationItem": {
        "reservationId": "number",
        "studentId": "number",
        "seatId": "number",
        "seatNo": "string",
        "roomId": "number",
        "roomName": "string",
        "campus": "string",
        "building": "string",
        "roomNo": "string",
        "startTime": "string",
        "endTime": "string",
        "status": "string",
    },
    "RoomItem": {
        "id": "number",
        "name": "string",
        "campus": "string",
        "building": "string",
        "roomNo": "string",
        "openScope": "string",
        "ownerDepartmentId": "number | undefined",
        "status": "string",
    },
    "SeatAdminItem": {
        "id": "number",
        "roomId": "number",
        "seatNo": "string",
        "nearPower": "boolean",
        "nearWindow": "boolean",
        "status": "string",
    },
    "OpeningRuleAdminItem": {
        "roomId": "number",
        "roomName": "string",
        "openStart": "string",
        "openEnd": "string",
        "status": "string",
    },
    "NotificationItem": {
        "id": "number",
        "receiverId": "number",
        "reservationId": "number",
        "type": "string",
        "title": "string",
        "content": "string",
        "status": "string",
        "createdAt": "string",
    },
    "ViolationItem": {
        "id": "number",
        "studentId": "number",
        "reservationId": "number",
        "violationType": "string",
        "occurredAt": "string",
        "description": "string",
    },
    "UserAdminItem": {
        "id": "number",
        "username": "string",
        "realName": "string",
        "departmentId": "number",
        "roles": "string[]",
        "status": "string",
        "userType": "string",
    },
}

# 类型映射
type_mapping = {
    "int": "number",
    "str": "string",
    "bool": "boolean",
    "datetime": "string",
    "date": "string",
    "time": "string",
    "list[str]": "string[]",
    "int | None": "number | undefined",
}


def check_consistency():
    issues = []

    for model_name in backend_models:
        if model_name not in frontend_models:
            issues.append(f"❌ 前端缺少模型: {model_name}")
            continue

        backend = backend_models[model_name]
        frontend = frontend_models[model_name]

        # 检查字段
        backend_fields = set(backend.keys())
        frontend_fields = set(frontend.keys())

        missing_in_frontend = backend_fields - frontend_fields
        missing_in_backend = frontend_fields - backend_fields

        if missing_in_frontend:
            issues.append(
                f"❌ {model_name}: 前端缺少字段 {missing_in_frontend}"
            )

        if missing_in_backend:
            issues.append(
                f"❌ {model_name}: 后端缺少字段 {missing_in_backend}"
            )

        # 检查类型
        for field in backend_fields & frontend_fields:
            backend_type = backend[field]
            frontend_type = frontend[field]
            expected_frontend_type = type_mapping.get(backend_type, backend_type)

            if frontend_type != expected_frontend_type:
                issues.append(
                    f"❌ {model_name}.{field}: 类型不匹配 - 后端: {backend_type}, 前端: {frontend_type}, 期望: {expected_frontend_type}"
                )

    # 检查前端独有的模型
    for model_name in frontend_models:
        if model_name not in backend_models:
            issues.append(f"⚠️  后端缺少模型: {model_name}")

    return issues


if __name__ == "__main__":
    print("=" * 60)
    print("数据模型一致性检查")
    print("=" * 60)

    issues = check_consistency()

    if not issues:
        print("\n✅ 所有模型定义一致！")
    else:
        print(f"\n发现 {len(issues)} 个问题:\n")
        for issue in issues:
            print(issue)

    print("\n" + "=" * 60)
