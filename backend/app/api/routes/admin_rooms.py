from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, Header

from app.api.route_context import RouteContext
from app.api.schemas import ApiResponse, CreateRoomRequest, UpdateOpeningRuleRequest, UpdateStatusRequest


def register_admin_room_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/admin/rooms", response_model=ApiResponse)
    def admin_rooms(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "room:view")
        return ApiResponse(data=[context.admin_room_item(room) for room in context.admin_service.list_rooms()])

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
        return ApiResponse(message="创建成功", data=context.admin_room_item(room))

    @app.put("/api/admin/rooms/{room_id}", response_model=ApiResponse)
    def admin_update_room(
        room_id: int,
        payload: CreateRoomRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        open_start = datetime.strptime(payload.open_start, "%H:%M").time() if payload.open_start else None
        open_end = datetime.strptime(payload.open_end, "%H:%M").time() if payload.open_end else None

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
        opening_rule = context.admin_service.get_opening_rule(room.id)
        return ApiResponse(message="更新成功", data=context.admin_room_item(room, opening_rule))

    @app.post("/api/admin/rooms/{room_id}/status", response_model=ApiResponse)
    def admin_update_room_status(
        room_id: int,
        payload: UpdateStatusRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "room:manage")
        room = context.admin_service.update_room_status(room_id, payload.status)
        context.record_audit(actor.id, "ROOM_STATUS_UPDATED", "room", room.id, f"自习室状态更新为 {payload.status}")
        return ApiResponse(message="状态更新成功", data=context.admin_room_item(room))

    @app.get("/api/admin/opening-rules", response_model=ApiResponse)
    def admin_opening_rules(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "room:view")
        return ApiResponse(data=[context.opening_rule_item(item) for item in context.admin_service.list_opening_rules()])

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
        context.record_audit(
            actor.id,
            "OPENING_RULE_UPDATED",
            "room",
            room_id,
            f"开放规则更新为 {payload.open_start}-{payload.open_end}",
        )
        return ApiResponse(message="更新成功", data=context.opening_rule_item(updated))
