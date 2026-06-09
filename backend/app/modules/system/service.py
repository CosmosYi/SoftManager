from __future__ import annotations

from datetime import date, timedelta

from app.domain.ports import DashboardStatsRepository


class SystemService:
    def __init__(self, repo: DashboardStatsRepository, today_provider=None) -> None:
        self.repo = repo
        self.today_provider = today_provider or date.today

    def dashboard_stats(self) -> dict[str, object]:
        all_seats = self.repo.list_seats()
        all_reservations = self.repo.list_reservations()
        current_reservations = [
            reservation
            for reservation in all_reservations
            if reservation.status in ["PENDING_SIGN_IN", "SIGNED_IN"]
        ]

        total_seats = len(all_seats)
        occupied_seats = len(current_reservations)
        available_seats = total_seats - occupied_seats
        reservation_rate = round((occupied_seats / total_seats * 100) if total_seats > 0 else 0, 1)

        violations = self.repo.list_violations()
        violation_rate = round((len(violations) / len(all_reservations) * 100) if all_reservations else 0, 1)

        room_usage: dict[str, int] = {}
        for reservation in current_reservations:
            room = self.repo.get_room(reservation.room_id)
            if room:
                room_usage[room.name] = room_usage.get(room.name, 0) + 1

        today = self.today_provider()
        daily_reservations = []
        for days_ago in range(6, -1, -1):
            current_date = today - timedelta(days=days_ago)
            count = len(
                [
                    reservation
                    for reservation in all_reservations
                    if reservation.start_at.date() == current_date
                ]
            )
            daily_reservations.append({"date": current_date.strftime("%m-%d"), "count": count})

        return {
            "totalSeats": total_seats,
            "occupiedSeats": occupied_seats,
            "availableSeats": available_seats,
            "reservationRate": reservation_rate,
            "violationRate": violation_rate,
            "dailyReservations": daily_reservations,
            "roomUsage": [
                {"name": name, "value": count}
                for name, count in sorted(room_usage.items(), key=lambda item: item[1], reverse=True)[:5]
            ],
        }


__all__ = ["SystemService"]
