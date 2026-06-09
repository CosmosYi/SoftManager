from __future__ import annotations

from fastapi import FastAPI, Header, Query

from app.api.route_context import RouteContext
from app.api.schemas import ApiResponse, AutoCancelRequest, GenerateSignCodeRequest


def register_admin_reservation_routes(app: FastAPI, context: RouteContext) -> None:
    @app.post("/api/admin/sign-codes", response_model=ApiResponse)
    def admin_generate_sign_code(
        payload: GenerateSignCodeRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        sign_code = context.sign_service.generate_room_code(payload.room_id, payload.sign_date)
        return ApiResponse(data=context.sign_code_item(sign_code))

    @app.post("/api/admin/tasks/auto-cancel", response_model=ApiResponse)
    def admin_auto_cancel(
        payload: AutoCancelRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        cancelled_reservations = context.sign_service.auto_cancel_no_show(payload.now)
        return ApiResponse(data=[context.reservation_item(reservation) for reservation in cancelled_reservations])

    @app.get("/api/admin/violations", response_model=ApiResponse)
    def admin_violations(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.require_permission(authorization, "violation:view")
        return ApiResponse(data=[context.violation_item(violation) for violation in context.sign_service.list_violations()])

    @app.get("/api/admin/notifications", response_model=ApiResponse)
    def admin_notifications(
        receiver_id: int | None = None,
        notification_type: str | None = Query(default=None, alias="type"),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:view")
        notifications = context.notification_service.list_all_notifications(
            receiver_id=receiver_id,
            notification_type=notification_type,
        )
        return ApiResponse(data=[context.notification_item(notification) for notification in notifications])

    @app.post("/api/admin/tasks/reminders", response_model=ApiResponse)
    def admin_generate_reminders(
        payload: AutoCancelRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        context.require_permission(authorization, "reservation:operate")
        notifications = context.notification_service.generate_due_notifications(payload.now)
        return ApiResponse(data=[context.notification_item(notification) for notification in notifications])
