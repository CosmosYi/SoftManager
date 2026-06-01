from __future__ import annotations

from datetime import timedelta

from fastapi import FastAPI, Header

from app.api.schemas import ApiResponse
from app.api.route_context import RouteContext


def register_system_routes(app: FastAPI, context: RouteContext) -> None:
    @app.get("/api/system/time", response_model=ApiResponse)
    def system_time() -> ApiResponse:
        return ApiResponse(
            data={
                "currentTime": context.clock.aware_now().isoformat(),
                "timezone": context.clock.timezone_name,
            }
        )

    @app.get("/api/stats/dashboard", response_model=ApiResponse)
    def stats_dashboard(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
        context.current_user(authorization)

        all_seats = context.repo.list_seats()
        all_reservations = context.repo.list_reservations()
        current_reservations = [r for r in all_reservations if r.status in ["PENDING_SIGN_IN", "SIGNED_IN"]]

        total_seats = len(all_seats)
        occupied_seats = len(current_reservations)
        available_seats = total_seats - occupied_seats
        reservation_rate = round((occupied_seats / total_seats * 100) if total_seats > 0 else 0, 1)

        violations = context.repo.list_violations()
        violation_rate = round((len(violations) / len(all_reservations) * 100) if all_reservations else 0, 1)

        completed_reservations = [
            reservation
            for reservation in all_reservations
            if reservation.status in ["SIGNED_IN", "NO_SHOW_CANCELLED", "CANCELLED_BY_STUDENT", "CANCELLED_BY_ADMIN"]
        ]
        signed_in_count = len([reservation for reservation in completed_reservations if reservation.status == "SIGNED_IN"])
        sign_in_rate = round((signed_in_count / len(completed_reservations) * 100) if completed_reservations else 0, 1)

        room_usage: dict[str, int] = {}
        for reservation in current_reservations:
            room = context.repo.get_room(reservation.room_id)
            if room:
                room_usage[room.name] = room_usage.get(room.name, 0) + 1

        room_usage_list = [
            {"name": name, "value": count}
            for name, count in sorted(room_usage.items(), key=lambda item: item[1], reverse=True)[:5]
        ]

        today = context.clock.now().date()
        daily_reservations = []
        for i in range(6, -1, -1):
            current_date = today - timedelta(days=i)
            count = len([reservation for reservation in all_reservations if reservation.start_at.date() == current_date])
            daily_reservations.append({"date": current_date.strftime("%m-%d"), "count": count})

        return ApiResponse(
            data={
                "totalSeats": total_seats,
                "occupiedSeats": occupied_seats,
                "availableSeats": available_seats,
                "reservationRate": reservation_rate,
                "signInRate": sign_in_rate,
                "violationRate": violation_rate,
                "dailyReservations": daily_reservations,
                "roomUsage": room_usage_list,
            }
        )
