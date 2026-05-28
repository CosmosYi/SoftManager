#!/usr/bin/env python3
"""
全面的前后端数据模型一致性检查
检查所有 API 接口的请求和响应类型
"""

# 后端响应模型（从 schemas.py）
backend_response_models = {
    "CurrentUserItem": {
        "id": "int",
        "username": "str",
        "realName": "str",
        "roles": "list[str]",
        "permissions": "list[str]",
    },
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
    "AuditLogItem": {
        "id": "int",
        "actorId": "int",
        "action": "str",
        "targetType": "str",
        "targetId": "int",
        "detail": "str",
        "createdAt": "datetime",
    },
    "SignCodeItem": {
        "id": "int",
        "roomId": "int",
        "date": "date",
        "code": "str",
    },
}

# 后端请求模型
backend_request_models = {
    "CreateRoomRequest": {
        "name": "str",
        "campus": "str",
        "building": "str",
        "room_no": "str (alias: roomNo)",
        "open_scope": "str (alias: openScope)",
        "owner_department_id": "int | None (alias: ownerDepartmentId)",
        "status": "str",
    },
    "CreateSeatRequest": {
        "room_id": "int (alias: roomId)",
        "seat_no": "str (alias: seatNo)",
        "near_power": "bool (alias: nearPower)",
        "near_window": "bool (alias: nearWindow)",
        "status": "str",
    },
    "UpdateStatusRequest": {
        "status": "str",
    },
    "CreateUserRequest": {
        "username": "str",
        "password": "str",
        "department_id": "int (alias: departmentId)",
        "roles": "list[str]",
        "real_name": "str (alias: realName)",
        "user_type": "str (alias: userType)",
        "status": "str",
    },
}

# 前端响应模型（从 api.ts）
frontend_response_models = {
    "CurrentUser": {
        "id": "number",
        "username": "string",
        "realName": "string",
        "roles": "string[]",
        "permissions": "string[]",
    },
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
    "AuditLogItem": {
        "id": "number",
        "actorId": "number",
        "action": "string",
        "targetType": "string",
        "targetId": "number",
        "detail": "string",
        "createdAt": "string",
    },
    "SignCodeItem": {
        "id": "number",
        "roomId": "number",
        "date": "string",
        "code": "string",
    },
}

# 前端请求模型
frontend_request_models = {
    "RoomFormPayload": {
        "name": "string",
        "campus": "string",
        "building": "string",
        "roomNo": "string",
        "openScope": "string",
        "ownerDepartmentId": "number | undefined",
        "status": "string",
    },
    "SeatFormPayload": {
        "roomId": "number",
        "seatNo": "string",
        "nearPower": "boolean",
        "nearWindow": "boolean",
        "status": "string",
    },
    "StatusChangePayload": {
        "status": "string",
    },
    "CreateUserPayload": {
        "username": "string",
        "password": "string",
        "departmentId": "number",
        "roles": "string[]",
        "realName": "string",
        "userType": "string",
        "status": "string",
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


def normalize_backend_type(backend_type: str) -> str:
    """标准化后端类型，移除 alias 信息"""
    if " (alias:" in backend_type:
        backend_type = backend_type.split(" (alias:")[0]
    return type_mapping.get(backend_type, backend_type)


def check_model_consistency(backend_models, frontend_models, model_type="响应"):
    issues = []

    # 映射后端模型名到前端模型名
    name_mapping = {
        "CurrentUserItem": "CurrentUser",
        "CreateRoomRequest": "RoomFormPayload",
        "CreateSeatRequest": "SeatFormPayload",
        "UpdateStatusRequest": "StatusChangePayload",
        "CreateUserRequest": "CreateUserPayload",
    }

    for backend_name, backend_fields in backend_models.items():
        frontend_name = name_mapping.get(backend_name, backend_name)

        if frontend_name not in frontend_models:
            issues.append(f"❌ [{model_type}] 前端缺少模型: {frontend_name} (后端: {backend_name})")
            continue

        frontend_fields = frontend_models[frontend_name]

        # 检查字段
        backend_field_names = set(backend_fields.keys())
        frontend_field_names = set(frontend_fields.keys())

        # 处理字段名映射（snake_case -> camelCase）
        backend_camel_fields = {}
        for field_name, field_type in backend_fields.items():
            # 提取 alias
            if " (alias:" in field_type:
                alias = field_type.split("(alias: ")[1].rstrip(")")
                backend_camel_fields[alias] = normalize_backend_type(field_type)
            else:
                # 转换 snake_case 到 camelCase
                camel_name = "".join(
                    word.capitalize() if i > 0 else word
                    for i, word in enumerate(field_name.split("_"))
                )
                backend_camel_fields[camel_name] = normalize_backend_type(field_type)

        backend_camel_names = set(backend_camel_fields.keys())
        missing_in_frontend = backend_camel_names - frontend_field_names
        missing_in_backend = frontend_field_names - backend_camel_names

        if missing_in_frontend:
            issues.append(
                f"❌ [{model_type}] {frontend_name}: 前端缺少字段 {missing_in_frontend}"
            )

        if missing_in_backend:
            issues.append(
                f"⚠️  [{model_type}] {frontend_name}: 后端缺少字段 {missing_in_backend}"
            )

        # 检查类型
        for field in backend_camel_names & frontend_field_names:
            backend_type = backend_camel_fields[field]
            frontend_type = frontend_fields[field]

            if frontend_type != backend_type:
                issues.append(
                    f"❌ [{model_type}] {frontend_name}.{field}: 类型不匹配 - 后端: {backend_type}, 前端: {frontend_type}"
                )

    return issues


if __name__ == "__main__":
    print("=" * 80)
    print("全面数据模型一致性检查")
    print("=" * 80)

    all_issues = []

    print("\n📋 检查响应模型...")
    response_issues = check_model_consistency(
        backend_response_models, frontend_response_models, "响应"
    )
    all_issues.extend(response_issues)

    print("\n📋 检查请求模型...")
    request_issues = check_model_consistency(
        backend_request_models, frontend_request_models, "请求"
    )
    all_issues.extend(request_issues)

    if not all_issues:
        print("\n✅ 所有模型定义完全一致！")
        print("\n检查项目:")
        print(f"  - 响应模型: {len(backend_response_models)} 个")
        print(f"  - 请求模型: {len(backend_request_models)} 个")
    else:
        print(f"\n⚠️  发现 {len(all_issues)} 个问题:\n")
        for issue in all_issues:
            print(issue)

    print("\n" + "=" * 80)
    exit(0 if not all_issues else 1)
