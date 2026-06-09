from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.route_context import RouteContext
from app.api.schemas import ApiResponse, CreateSeatRequest, UpdateStatusRequest


def register_admin_seat_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/admin/seats", response_model=ApiResponse)
    def admin_seats(
        room_id: int | None = None,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "seat:view")
        return ApiResponse(data=[context.admin_seat_item(seat) for seat in context.admin_service.list_seats(room_id)])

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
        return ApiResponse(message="创建成功", data=context.admin_seat_item(seat))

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
        return ApiResponse(message="更新成功", data=context.admin_seat_item(seat))

    @app.post("/api/admin/seats/{seat_id}/status", response_model=ApiResponse)
    def admin_update_seat_status(
        seat_id: int,
        payload: UpdateStatusRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        actor = context.require_permission(authorization, "seat:manage")
        seat = context.admin_service.update_seat_status(seat_id, payload.status)
        context.record_audit(actor.id, "SEAT_STATUS_UPDATED", "seat", seat.id, f"座位状态更新为 {payload.status}")
        return ApiResponse(message="状态更新成功", data=context.admin_seat_item(seat))
