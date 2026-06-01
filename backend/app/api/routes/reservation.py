from __future__ import annotations

from datetime import date, datetime, time

from fastapi import FastAPI, Header, Query

from app.api.schemas import (
    ApiResponse,
    CreateReservationRequest,
    NotificationItem,
    ReservationItem,
    SeatSearchItem,
    SignInRequest,
)
from app.api.route_context import RouteContext


def register_reservation_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get(
        "/api/seats/search",
        response_model=ApiResponse,
        tags=["座位"],
        summary="搜索可用座位",
        description="根据时间段和座位属性搜索可预约的座位",
    )
    def search_seats(
        reservation_date: date = Query(alias="date", description="预约日期，格式：YYYY-MM-DD"),
        start_time: time = Query(alias="start_time", description="开始时间，格式：HH:MM"),
        end_time: time = Query(alias="end_time", description="结束时间，格式：HH:MM"),
        near_power: bool | None = Query(default=None, description="是否靠近电源"),
        near_window: bool | None = Query(default=None, description="是否靠近窗户"),
        campus: str | None = Query(default=None, description="校区"),
        room_id: int | None = Query(default=None, description="自习室 ID"),
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        student_id = context.current_user(authorization).id
        start_at = datetime.combine(reservation_date, start_time)
        end_at = datetime.combine(reservation_date, end_time)
        seats = context.reservation_service.search_available_seats(
            student_id,
            start_at,
            end_at,
            near_power,
            near_window,
            campus=campus,
            room_id=room_id,
        )

        result = []
        for seat in seats:
            room = context.repo.get_room(seat.room_id)
            result.append(
                SeatSearchItem(
                    seatId=seat.id,
                    seatNo=seat.seat_no,
                    roomId=seat.room_id,
                    roomName=room.name if room else "",
                    campus=room.campus if room else "",
                    building=room.building if room else "",
                    roomNo=room.room_no if room else "",
                    nearPower=seat.near_power,
                    nearWindow=seat.near_window,
                ).model_dump()
            )
        return ApiResponse(data=result)

    @app.post("/api/reservations", response_model=ApiResponse, tags=["预约"], summary="创建预约", description="学生创建座位预约")
    def create_reservation(
        payload: CreateReservationRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        student_id = context.current_user(authorization).id
        reservation = context.reservation_service.create_reservation(student_id, payload.seat_id, payload.start_at(), payload.end_at())
        seat = context.repo.get_seat(reservation.seat_id)
        room = context.repo.get_room(reservation.room_id)
        return ApiResponse(
            message="预约成功",
            data=ReservationItem(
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
            ).model_dump(),
        )

    @app.get("/api/reservations/current", response_model=ApiResponse)
    def current_reservations(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        user = context.current_user(authorization)
        reservations = context.reservation_service.list_current_reservations(user.id)

        result = []
        for item in reservations:
            seat = context.repo.get_seat(item.seat_id)
            room = context.repo.get_room(item.room_id)
            result.append(
                ReservationItem(
                    reservationId=item.id,
                    studentId=item.student_id,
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
                ).model_dump()
            )
        return ApiResponse(data=result)

    @app.get("/api/reservations/history", response_model=ApiResponse)
    def reservation_history(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        user = context.current_user(authorization)
        reservations = context.reservation_service.list_reservation_history(user.id)

        result = []
        for item in reservations:
            seat = context.repo.get_seat(item.seat_id)
            room = context.repo.get_room(item.room_id)
            result.append(
                ReservationItem(
                    reservationId=item.id,
                    studentId=item.student_id,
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
                ).model_dump()
            )
        return ApiResponse(data=result)

    @app.post("/api/reservations/{reservation_id}/cancel", response_model=ApiResponse)
    def cancel_reservation(
        reservation_id: int,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        user = context.current_user(authorization)
        reservation = context.reservation_service.cancel_reservation(user.id, reservation_id)
        seat = context.repo.get_seat(reservation.seat_id)
        room = context.repo.get_room(reservation.room_id)

        return ApiResponse(
            message="取消成功",
            data=ReservationItem(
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
            ).model_dump(),
        )

    @app.post("/api/reservations/{reservation_id}/sign-in", response_model=ApiResponse)
    def sign_in(
        reservation_id: int,
        payload: SignInRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        user = context.current_user(authorization)
        reservation = context.sign_service.sign_in(user.id, reservation_id, payload.code, payload.now)
        seat = context.repo.get_seat(reservation.seat_id)
        room = context.repo.get_room(reservation.room_id)

        return ApiResponse(
            message="签到成功",
            data=ReservationItem(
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
            ).model_dump(),
        )

    @app.get("/api/notifications", response_model=ApiResponse)
    def notifications(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        user = context.current_user(authorization)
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
                for notification in context.notification_service.list_notifications(user.id)
            ]
        )
