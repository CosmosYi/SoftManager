from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, Header, Query

from app.api.schemas import (
    AdminReservationItem,
    ApiResponse,
    AuditLogItem,
    AutoCancelRequest,
    CreateReservationRequest,
    CreateRoomRequest,
    CreateSeatRequest,
    CreateUserRequest,
    GenerateSignCodeRequest,
    NotificationItem,
    OpeningRuleAdminItem,
    ReservationItem,
    RoomItem,
    SeatAdminItem,
    SignCodeItem,
    UpdateOpeningRuleRequest,
    UpdateParameterRequest,
    UpdateRolePermissionsRequest,
    UpdateStatusRequest,
    UpdateUserRequest,
    UpdateUserRolesRequest,
    UserAdminItem,
    ViolationItem,
)
from app.api.pagination import PageRequest, PageResponse
from app.api.route_context import RouteContext
from app.modules.reservation.service import ReservationError


def register_admin_routes(app: FastAPI, context: RouteContext) -> None:
    def page_payload(items: list[dict], total: int, page: int, page_size: int) -> dict:
        return PageResponse.create(items=items, total=total, page=page, page_size=page_size).model_dump()

    def page_request(page: int | None, page_size: int | None) -> PageRequest:
        return PageRequest(page=page or 1, page_size=page_size or 20)

    def to_admin_reservation_item(item) -> AdminReservationItem:
        user = context.repo.get_user(item.student_id)
        seat = context.repo.get_seat(item.seat_id)
        room = context.repo.get_room(item.room_id)
        return AdminReservationItem(
            reservationId=item.id,
            studentId=item.student_id,
            studentName=user.real_name if user else "",
            username=user.username if user else "",
            seatId=item.seat_id,
            seatNo=seat.seat_no if seat else "",
            roomId=item.room_id,
            roomName=room.name if room else "",
            campus=room.campus if room else "",
            building=room.building if room else "",
            roomNo=room.room_no if room else "",
            startTime=item.start_at,
            endTime=item.end_at,
            status=item.status,
        )

    @app.get("/api/admin/rooms", response_model=ApiResponse)
    def admin_rooms(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "room:view")
        items = []
        for room in context.admin_service.list_rooms():
            items.append(
                RoomItem(
                    id=room.id,
                    name=room.name,
                    campus=room.campus,
                    building=room.building,
                    roomNo=room.room_no,
                    openScope=room.open_scope,
                    ownerDepartmentId=room.owner_department_id,
                    status=room.status,
                ).model_dump()
            )
        return ApiResponse(data=items)

    @app.post("/api/admin/rooms", response_model=ApiResponse)
    def admin_create_room(
        payload: CreateRoomRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        room = context.admin_service.create_room(
            name=payload.name,
            campus=payload.campus,
            building=payload.building,
            room_no=payload.room_no,
            open_scope=payload.open_scope,
            owner_department_id=payload.owner_department_id,
            status=payload.status,
        )
        context.record_audit(actor.id, "ROOM_CREATED", "room", room.id, f"创建自习室 {room.name}")
        return ApiResponse(
            message="创建成功",
            data=RoomItem(
                id=room.id,
                name=room.name,
                campus=room.campus,
                building=room.building,
                roomNo=room.room_no,
                openScope=room.open_scope,
                ownerDepartmentId=room.owner_department_id,
                status=room.status,
            ).model_dump(),
        )

    @app.put("/api/admin/rooms/{room_id}", response_model=ApiResponse)
    def admin_update_room(
        room_id: int,
        payload: CreateRoomRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        open_start = datetime.strptime(payload.open_start, "%H:%M").time() if getattr(payload, "open_start", None) else None
        open_end = datetime.strptime(payload.open_end, "%H:%M").time() if getattr(payload, "open_end", None) else None

        room = context.admin_service.update_room(
            room_id=room_id,
            name=payload.name,
            campus=payload.campus,
            building=payload.building,
            room_no=payload.room_no,
            open_scope=payload.open_scope,
            owner_department_id=payload.owner_department_id,
            status=payload.status,
            open_start=open_start,
            open_end=open_end,
        )
        context.record_audit(actor.id, "ROOM_UPDATED", "room", room.id, f"更新自习室 {room.name}")
        opening_rule = context.repo.get_opening_rule(room.id)
        return ApiResponse(
            message="更新成功",
            data=RoomItem(
                id=room.id,
                name=room.name,
                campus=room.campus,
                building=room.building,
                roomNo=room.room_no,
                openScope=room.open_scope,
                ownerDepartmentId=room.owner_department_id,
                status=room.status,
                openStart=opening_rule.open_start.strftime("%H:%M:%S") if opening_rule else None,
                openEnd=opening_rule.open_end.strftime("%H:%M:%S") if opening_rule else None,
            ).model_dump(),
        )

    @app.post("/api/admin/rooms/{room_id}/status", response_model=ApiResponse)
    def admin_update_room_status(
        room_id: int,
        payload: UpdateStatusRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        room = context.admin_service.update_room_status(room_id, payload.status)
        context.record_audit(actor.id, "ROOM_STATUS_UPDATED", "room", room.id, f"自习室状态更新为 {payload.status}")
        return ApiResponse(
            message="状态更新成功",
            data=RoomItem(
                id=room.id,
                name=room.name,
                campus=room.campus,
                building=room.building,
                roomNo=room.room_no,
                openScope=room.open_scope,
                ownerDepartmentId=room.owner_department_id,
                status=room.status,
            ).model_dump(),
        )

    @app.get("/api/admin/seats", response_model=ApiResponse)
    def admin_seats(room_id: int | None = None, authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "seat:view")
        return ApiResponse(
            data=[
                SeatAdminItem(
                    id=seat.id,
                    roomId=seat.room_id,
                    seatNo=seat.seat_no,
                    nearPower=seat.near_power,
                    nearWindow=seat.near_window,
                    status=seat.status,
                ).model_dump()
                for seat in context.admin_service.list_seats(room_id)
            ]
        )

    @app.get("/api/admin/opening-rules", response_model=ApiResponse)
    def admin_opening_rules(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "room:view")
        return ApiResponse(data=[OpeningRuleAdminItem(**item).model_dump() for item in context.admin_service.list_opening_rules()])

    @app.put("/api/admin/opening-rules/{room_id}", response_model=ApiResponse)
    def admin_update_opening_rule(
        room_id: int,
        payload: UpdateOpeningRuleRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        updated = context.admin_service.update_opening_rule(
            room_id=room_id,
            open_start=payload.open_start,
            open_end=payload.open_end,
            status=payload.status,
        )
        context.record_audit(actor.id, "OPENING_RULE_UPDATED", "room", room_id, f"开放规则更新为 {payload.open_start}-{payload.open_end}")
        return ApiResponse(message="更新成功", data=OpeningRuleAdminItem(**updated).model_dump())

    @app.post("/api/admin/seats", response_model=ApiResponse)
    def admin_create_seat(
        payload: CreateSeatRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "seat:manage")
        seat = context.admin_service.create_seat(
            room_id=payload.room_id,
            seat_no=payload.seat_no,
            near_power=payload.near_power,
            near_window=payload.near_window,
            status=payload.status,
        )
        context.record_audit(actor.id, "SEAT_CREATED", "seat", seat.id, f"创建座位 {seat.seat_no}")
        return ApiResponse(
            message="创建成功",
            data=SeatAdminItem(
                id=seat.id,
                roomId=seat.room_id,
                seatNo=seat.seat_no,
                nearPower=seat.near_power,
                nearWindow=seat.near_window,
                status=seat.status,
            ).model_dump(),
        )

    @app.put("/api/admin/seats/{seat_id}", response_model=ApiResponse)
    def admin_update_seat(
        seat_id: int,
        payload: CreateSeatRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "seat:manage")
        seat = context.admin_service.update_seat(
            seat_id=seat_id,
            room_id=payload.room_id,
            seat_no=payload.seat_no,
            near_power=payload.near_power,
            near_window=payload.near_window,
            status=payload.status,
        )
        context.record_audit(actor.id, "SEAT_UPDATED", "seat", seat.id, f"更新座位 {seat.seat_no}")
        return ApiResponse(
            message="更新成功",
            data=SeatAdminItem(
                id=seat.id,
                roomId=seat.room_id,
                seatNo=seat.seat_no,
                nearPower=seat.near_power,
                nearWindow=seat.near_window,
                status=seat.status,
            ).model_dump(),
        )

    @app.post("/api/admin/seats/{seat_id}/status", response_model=ApiResponse)
    def admin_update_seat_status(
        seat_id: int,
        payload: UpdateStatusRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "seat:manage")
        seat = context.admin_service.update_seat_status(seat_id, payload.status)
        context.record_audit(actor.id, "SEAT_STATUS_UPDATED", "seat", seat.id, f"座位状态更新为 {payload.status}")
        return ApiResponse(
            message="状态更新成功",
            data=SeatAdminItem(
                id=seat.id,
                roomId=seat.room_id,
                seatNo=seat.seat_no,
                nearPower=seat.near_power,
                nearWindow=seat.near_window,
                status=seat.status,
            ).model_dump(),
        )

    @app.get("/api/admin/parameters", response_model=ApiResponse)
    def admin_parameters(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "system:param")
        return ApiResponse(data=context.admin_service.list_system_parameters())

    @app.put("/api/admin/parameters/{key}", response_model=ApiResponse)
    def admin_update_parameter(
        key: str,
        payload: UpdateParameterRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "system:param")
        updated = context.admin_service.update_system_parameter(key, payload.value)
        context.record_audit(actor.id, "SYSTEM_PARAMETER_UPDATED", "system_parameter", 0, f"{key}={payload.value}")
        return ApiResponse(message="更新成功", data=updated)

    @app.get("/api/admin/reservations", response_model=ApiResponse)
    def admin_reservations(
        page: int | None = Query(default=None, ge=1),
        page_size: int | None = Query(default=None, ge=1, le=100),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:view")
        if page is None and page_size is None:
            return ApiResponse(data=[to_admin_reservation_item(item).model_dump() for item in context.admin_service.list_reservations()])

        page_req = page_request(page, page_size)
        items, total = context.admin_service.list_reservations_page(limit=page_req.limit(), offset=page_req.offset())
        return ApiResponse(data=page_payload([to_admin_reservation_item(item).model_dump() for item in items], total, page_req.page, page_req.page_size))

    @app.post("/api/admin/reservations", response_model=ApiResponse)
    def admin_create_reservation(
        payload: CreateReservationRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "reservation:operate")
        if payload.student_id is None:
            raise ReservationError("缺少学生 ID")
        reservation = context.admin_service.create_reservation_for_student(
            context.reservation_service,
            payload.student_id,
            payload.seat_id,
            payload.start_at(),
            payload.end_at(),
        )
        context.record_audit(actor.id, "ADMIN_RESERVATION_CREATED", "reservation", reservation.id, f"代预约学生 {payload.student_id}")
        return ApiResponse(message="代预约成功", data=to_admin_reservation_item(reservation).model_dump())

    @app.post("/api/admin/reservations/{reservation_id}/cancel", response_model=ApiResponse)
    def admin_cancel_reservation(
        reservation_id: int,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "reservation:operate")
        reservation = context.admin_service.cancel_reservation_for_student(reservation_id)
        context.record_audit(actor.id, "ADMIN_RESERVATION_CANCELLED", "reservation", reservation.id, "管理员取消预约")
        return ApiResponse(message="取消成功", data=to_admin_reservation_item(reservation).model_dump())

    @app.post("/api/admin/sign-codes", response_model=ApiResponse)
    def admin_generate_sign_code(
        payload: GenerateSignCodeRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        sign_code = context.sign_service.generate_room_code(payload.room_id, payload.sign_date)
        return ApiResponse(
            data=SignCodeItem(
                id=sign_code.id,
                roomId=sign_code.room_id,
                date=sign_code.sign_date,
                code=sign_code.code,
            ).model_dump()
        )

    @app.post("/api/admin/tasks/auto-cancel", response_model=ApiResponse)
    def admin_auto_cancel(
        payload: AutoCancelRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        cancelled_reservations = context.sign_service.auto_cancel_no_show(payload.now)

        result = []
        for reservation in cancelled_reservations:
            seat = context.repo.get_seat(reservation.seat_id)
            room = context.repo.get_room(reservation.room_id)
            result.append(
                ReservationItem(
                    reservationId=reservation.id,
                    studentId=reservation.student_id,
                    seatId=reservation.seat_id,
                    seatNo=seat.seat_no if seat else "",
                    roomId=reservation.room_id,
                    roomName=room.name if room else "",
                    campus=room.campus if room else "",
                    building=room.building if room else "",
                    roomNo=room.room_no if room else "",
                    startTime=reservation.start_at,
                    endTime=reservation.end_at,
                    status=reservation.status,
                ).model_dump()
            )

        return ApiResponse(data=result)

    @app.get("/api/admin/violations", response_model=ApiResponse)
    def admin_violations(
        page: int | None = Query(default=None, ge=1),
        page_size: int | None = Query(default=None, ge=1, le=100),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "violation:view")
        if page is None and page_size is None:
            violations = context.sign_service.list_violations()
            return ApiResponse(
                data=[
                    ViolationItem(
                        id=violation.id,
                        studentId=violation.student_id,
                        reservationId=violation.reservation_id,
                        violationType=violation.violation_type,
                        occurredAt=violation.occurred_at,
                        description=violation.description,
                    ).model_dump()
                    for violation in violations
                ]
            )

        page_req = page_request(page, page_size)
        violations, total = context.sign_service.list_violations_page(limit=page_req.limit(), offset=page_req.offset())
        return ApiResponse(
            data=page_payload(
                [
                    ViolationItem(
                        id=violation.id,
                        studentId=violation.student_id,
                        reservationId=violation.reservation_id,
                        violationType=violation.violation_type,
                        occurredAt=violation.occurred_at,
                        description=violation.description,
                    ).model_dump()
                    for violation in violations
                ],
                total,
                page_req.page,
                page_req.page_size,
            )
        )

    @app.get("/api/admin/notifications", response_model=ApiResponse)
    def admin_notifications(
        receiver_id: int | None = None,
        notification_type: str | None = Query(default=None, alias="type"),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:view")
        return ApiResponse(
            data=[
                NotificationItem(
                    id=notification.id,
                    receiverId=notification.receiver_id,
                    reservationId=notification.reservation_id,
                    type=notification.type,
                    title=notification.title,
                    content=notification.content,
                    status=notification.status,
                    createdAt=notification.created_at,
                ).model_dump()
                for notification in context.notification_service.list_all_notifications(
                    receiver_id=receiver_id,
                    notification_type=notification_type,
                )
            ]
        )

    @app.post("/api/admin/tasks/reminders", response_model=ApiResponse)
    def admin_generate_reminders(
        payload: AutoCancelRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        return ApiResponse(
            data=[
                NotificationItem(
                    id=notification.id,
                    receiverId=notification.receiver_id,
                    reservationId=notification.reservation_id,
                    type=notification.type,
                    title=notification.title,
                    content=notification.content,
                    status=notification.status,
                    createdAt=notification.created_at,
                ).model_dump()
                for notification in context.notification_service.generate_due_notifications(payload.now)
            ]
        )

    @app.get("/api/admin/rbac/roles", response_model=ApiResponse)
    def admin_rbac_roles(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "rbac:manage")
        return ApiResponse(data=context.rbac_service.list_roles())

    @app.put("/api/admin/rbac/roles/{role}/permissions", response_model=ApiResponse)
    def admin_update_role_permissions(
        role: str,
        payload: UpdateRolePermissionsRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = context.rbac_service.update_role_permissions(role, payload.permissions)
        context.record_audit(actor.id, "RBAC_ROLE_UPDATED", "role", 0, f"角色 {role} 权限更新")
        return ApiResponse(data=updated)

    @app.put("/api/admin/rbac/users/{user_id}/roles", response_model=ApiResponse)
    def admin_update_user_roles(
        user_id: int,
        payload: UpdateUserRolesRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = context.rbac_service.update_user_roles(user_id, payload.roles)
        context.record_audit(actor.id, "RBAC_USER_ROLES_UPDATED", "user", user_id, f"用户角色更新为 {','.join(payload.roles)}")
        return ApiResponse(data=updated)

    @app.get("/api/admin/users", response_model=ApiResponse)
    def admin_users(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "rbac:manage")
        return ApiResponse(data=[UserAdminItem(**item).model_dump() for item in context.rbac_service.list_users()])

    @app.post("/api/admin/users", response_model=ApiResponse)
    def admin_create_user(
        payload: CreateUserRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        created = UserAdminItem(
            **context.rbac_service.create_user(
                username=payload.username,
                password=payload.password,
                department_id=payload.department_id,
                roles=payload.roles,
                real_name=payload.real_name,
                user_type=payload.user_type,
                status=payload.status,
            )
        ).model_dump()
        context.record_audit(actor.id, "USER_CREATED", "user", created["id"], f"创建用户 {created['username']}")
        return ApiResponse(message="创建成功", data=created)

    @app.put("/api/admin/users/{user_id}", response_model=ApiResponse)
    def admin_update_user(
        user_id: int,
        payload: UpdateUserRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "rbac:manage")
        updated = UserAdminItem(
            **context.rbac_service.update_user(
                user_id=user_id,
                department_id=payload.department_id,
                status=payload.status,
                real_name=payload.real_name,
            )
        ).model_dump()
        context.record_audit(actor.id, "USER_UPDATED", "user", user_id, f"用户状态更新为 {payload.status}")
        return ApiResponse(data=updated)

    @app.get("/api/admin/audit-logs", response_model=ApiResponse)
    def admin_audit_logs(
        actor_id: int | None = None,
        action: str | None = None,
        page: int | None = Query(default=None, ge=1),
        page_size: int | None = Query(default=None, ge=1, le=100),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:view")
        if page is None and page_size is None:
            return ApiResponse(data=[AuditLogItem(**item).model_dump() for item in context.audit_log_service.list_logs(actor_id=actor_id, action=action)])

        page_req = page_request(page, page_size)
        items, total = context.audit_log_service.list_logs_page(
            limit=page_req.limit(),
            offset=page_req.offset(),
            actor_id=actor_id,
            action=action,
        )
        return ApiResponse(data=page_payload([AuditLogItem(**item).model_dump() for item in items], total, page_req.page, page_req.page_size))
