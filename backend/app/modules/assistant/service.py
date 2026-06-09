from __future__ import annotations

from datetime import datetime, timedelta

from app.core.exceptions import AppError
from app.domain import Reservation, Seat
from app.domain.ports import AgentReservationRepository, PresenterRepository, ReservationRepository
from app.modules.assistant.intent_provider import IntentProvider
from app.modules.reservation.service import ReservationService


def _parse_seat_preferences(message: str) -> tuple[bool, bool]:
    normalized = message.strip()
    near_power = "插座" in normalized or "充电" in normalized
    near_window = "靠窗" in normalized or "窗" in normalized
    return near_power, near_window


def _resolve_time_range(message: str, now: datetime) -> tuple[datetime, datetime]:
    target_date = now.date()
    if "明天" in message:
        target_date = now.date() + timedelta(days=1)
    if "上午" in message:
        return _ensure_future_range(
            datetime.combine(target_date, datetime.strptime("09:00", "%H:%M").time()),
            datetime.combine(target_date, datetime.strptime("12:00", "%H:%M").time()),
            now,
        )
    if "下午" in message:
        return _ensure_future_range(
            datetime.combine(target_date, datetime.strptime("14:00", "%H:%M").time()),
            datetime.combine(target_date, datetime.strptime("18:00", "%H:%M").time()),
            now,
        )
    if "晚上" in message or "今晚" in message:
        return _ensure_future_range(
            datetime.combine(target_date, datetime.strptime("18:00", "%H:%M").time()),
            datetime.combine(target_date, datetime.strptime("22:00", "%H:%M").time()),
            now,
        )
    return _ensure_future_range(
        datetime.combine(target_date, datetime.strptime("18:00", "%H:%M").time()),
        datetime.combine(target_date, datetime.strptime("20:00", "%H:%M").time()),
        now,
    )


def _ensure_future_range(start_at: datetime, end_at: datetime, now: datetime) -> tuple[datetime, datetime]:
    if start_at >= now:
        return start_at, end_at
    if end_at > now:
        return now.replace(second=0, microsecond=0), end_at
    return start_at + timedelta(days=1), end_at + timedelta(days=1)


def _seat_item(repo: PresenterRepository, seat: Seat, start_at: datetime, end_at: datetime) -> dict[str, object]:
    room = repo.get_room(seat.room_id)
    return {
        "seatId": seat.id,
        "seatNo": seat.seat_no,
        "roomId": seat.room_id,
        "roomName": room.name if room else "",
        "nearPower": seat.near_power,
        "nearWindow": seat.near_window,
        "startTime": start_at.isoformat(),
        "endTime": end_at.isoformat(),
    }


def _reservation_item(reservation: Reservation) -> dict[str, object]:
    return {
        "reservationId": reservation.id,
        "studentId": reservation.student_id,
        "seatId": reservation.seat_id,
        "roomId": reservation.room_id,
        "status": reservation.status,
        "startTime": reservation.start_at.isoformat(),
        "endTime": reservation.end_at.isoformat(),
    }


class AssistantService:
    def __init__(self, repo: ReservationRepository, intent_provider: IntentProvider | None = None, now_provider=None) -> None:
        self.repo = repo
        self.reservation_service = ReservationService(repo)
        self.intent_provider = intent_provider
        self.now_provider = now_provider or datetime.now

    def chat(self, student_id: int, message: str, now: datetime | None = None) -> dict[str, object]:
        current_time = now or self.now_provider()
        normalized = message.strip()
        provider_result = self._parse_with_provider(normalized, current_time)

        if provider_result is not None:
            return self._build_from_parsed(student_id, provider_result, parser="llm", now=current_time)

        if "我今天" in normalized and ("定了" in normalized or "预约" in normalized):
            reservations = [
                reservation
                for reservation in self.reservation_service.list_reservation_history(student_id)
                if reservation.start_at.date() == current_time.date()
            ]
            return {
                "intent": "QUERY_MY_RESERVATION",
                "parser": "rule",
                "reply": f"今天共有 {len(reservations)} 条预约记录。",
                "reservations": [
                    {
                        "reservationId": item.id,
                        "seatId": item.seat_id,
                        "roomId": item.room_id,
                        "status": item.status,
                        "startTime": item.start_at.isoformat(),
                        "endTime": item.end_at.isoformat(),
                    }
                    for item in reservations
                ],
            }

        near_power, near_window = _parse_seat_preferences(normalized)
        start_at, end_at = _resolve_time_range(normalized, current_time)
        seats = self.reservation_service.search_available_seats(
            student_id=student_id,
            start_at=start_at,
            end_at=end_at,
            near_power=near_power or None,
            near_window=near_window or None,
        )
        return {
            "intent": "SEARCH_AVAILABLE_SEATS",
            "parser": "rule",
            "reply": f"共找到 {len(seats)} 个可用座位。",
            "seats": [_seat_item(self.repo, seat, start_at, end_at) for seat in seats],
        }

    def _parse_with_provider(self, message: str, now: datetime) -> dict[str, object] | None:
        if self.intent_provider is None:
            return None
        try:
            return self.intent_provider.parse_assistant_message(message, now)
        except Exception:
            return None

    def _build_from_parsed(
        self,
        student_id: int,
        parsed: dict[str, object],
        parser: str,
        now: datetime,
    ) -> dict[str, object]:
        action = str(parsed.get("action", "SEARCH_AVAILABLE_SEATS"))
        if action == "QUERY_MY_RESERVATION":
            reservations = self.reservation_service.list_reservation_history(student_id)
            return {
                "intent": "QUERY_MY_RESERVATION",
                "parser": parser,
                "reply": str(parsed.get("reply", f"共有 {len(reservations)} 条预约记录。")),
                "reservations": [_reservation_item(item) for item in reservations],
            }

        start_at, end_at = _ensure_future_range(
            datetime.fromisoformat(str(parsed["startAt"])),
            datetime.fromisoformat(str(parsed["endAt"])),
            now,
        )
        near_power = bool(parsed.get("nearPower", False))
        near_window = bool(parsed.get("nearWindow", False))
        seats = self.reservation_service.search_available_seats(
            student_id=student_id,
            start_at=start_at,
            end_at=end_at,
            near_power=near_power or None,
            near_window=near_window or None,
        )
        return {
            "intent": "SEARCH_AVAILABLE_SEATS",
            "parser": parser,
            "reply": str(parsed.get("reply", f"共找到 {len(seats)} 个可用座位。")),
            "seats": [_seat_item(self.repo, seat, start_at, end_at) for seat in seats],
        }


class AgentReservationService:
    def __init__(
        self,
        repo: AgentReservationRepository,
        intent_provider: IntentProvider | None = None,
        reservation_service: ReservationService | None = None,
        now_provider=None,
    ) -> None:
        self.repo = repo
        self.reservation_service = reservation_service or ReservationService(repo)
        self.intent_provider = intent_provider
        self.now_provider = now_provider or datetime.now

    def preview(self, student_id: int, message: str, now: datetime | None = None, auto_confirm: bool = False) -> dict[str, object]:
        self._ensure_enabled()
        current_time = now or self.now_provider()
        normalized = message.strip()
        parsed = self._parse_request(normalized, current_time)
        near_power = bool(parsed["nearPower"])
        near_window = bool(parsed["nearWindow"])
        start_at = parsed["startAt"]
        end_at = parsed["endAt"]
        parser = str(parsed["parser"])
        seats = self.reservation_service.search_available_seats(
            student_id=student_id,
            start_at=start_at,
            end_at=end_at,
            near_power=near_power or None,
            near_window=near_window or None,
        )
        if not seats:
            raise AppError("未找到符合条件的可预约座位", 404)

        ranked = self._rank_candidates(seats, near_power, near_window)
        recommended = ranked[0]
        confirmation_payload = {
            "seatId": recommended.id,
            "date": start_at.date().isoformat(),
            "startTime": start_at.strftime("%H:%M"),
            "endTime": end_at.strftime("%H:%M"),
        }
        response = {
            "intent": "AGENT_AUTO_RESERVE",
            "parser": parser,
            "reply": str(parsed.get("reply", f"已为你生成 {len(ranked)} 个候选方案，优先推荐 {recommended.seat_no}。")),
            "parsed": {
                "date": start_at.date().isoformat(),
                "startTime": start_at.strftime("%H:%M"),
                "endTime": end_at.strftime("%H:%M"),
                "nearPower": near_power,
                "nearWindow": near_window,
            },
            "candidates": [_seat_item(self.repo, seat, start_at, end_at) for seat in ranked[:5]],
            "recommendedSeat": _seat_item(self.repo, recommended, start_at, end_at),
            "confirmationRequired": True,
            "autoConfirmed": False,
            "confirmationPayload": confirmation_payload,
            "reservation": None,
        }

        if auto_confirm and self._can_auto_confirm(ranked):
            reservation = self.reservation_service.create_reservation(
                student_id=student_id,
                seat_id=recommended.id,
                start_at=start_at,
                end_at=end_at,
            )
            response["reply"] = f"已自动为你预约 {recommended.seat_no}。"
            response["confirmationRequired"] = False
            response["autoConfirmed"] = True
            response["reservation"] = _reservation_item(reservation)

        return response

    def confirm(self, student_id: int, payload: dict[str, object]) -> dict[str, object]:
        seat_id = int(payload["seatId"])
        reservation_date = datetime.strptime(str(payload["date"]), "%Y-%m-%d").date()
        start_time = datetime.strptime(str(payload["startTime"]), "%H:%M").time()
        end_time = datetime.strptime(str(payload["endTime"]), "%H:%M").time()
        reservation = self.reservation_service.create_reservation(
            student_id=student_id,
            seat_id=seat_id,
            start_at=datetime.combine(reservation_date, start_time),
            end_at=datetime.combine(reservation_date, end_time),
        )
        return _reservation_item(reservation)

    def _ensure_enabled(self) -> None:
        parameters = self.repo.list_system_parameters()
        if parameters.get("agent_auto_reserve_enabled", "1") != "1":
            raise AppError("Agent 自动预约功能暂未开放", 403)

    def _can_auto_confirm(self, ranked: list[Seat]) -> bool:
        parameters = self.repo.list_system_parameters()
        return parameters.get("agent_auto_reserve_auto_confirm_enabled", "1") == "1" and len(ranked) == 1

    def _parse_request(self, message: str, now: datetime) -> dict[str, object]:
        if self.intent_provider is not None:
            try:
                parsed = self.intent_provider.parse_agent_request(message, now)
                if parsed is not None:
                    return {
                        "startAt": datetime.fromisoformat(str(parsed["startAt"])),
                        "endAt": datetime.fromisoformat(str(parsed["endAt"])),
                        "nearPower": bool(parsed.get("nearPower", False)),
                        "nearWindow": bool(parsed.get("nearWindow", False)),
                        "reply": parsed.get("reply"),
                        "parser": "llm",
                    }
            except Exception:
                pass

        near_power, near_window = _parse_seat_preferences(message)
        start_at, end_at = _resolve_time_range(message, now)
        return {
            "startAt": start_at,
            "endAt": end_at,
            "nearPower": near_power,
            "nearWindow": near_window,
            "reply": None,
            "parser": "rule",
        }

    def _rank_candidates(self, seats: list[Seat], near_power: bool, near_window: bool) -> list[Seat]:
        def seat_score(seat: Seat) -> tuple[int, int, str]:
            score = 0
            if near_power and seat.near_power:
                score += 2
            if near_window and seat.near_window:
                score += 2
            room = self.repo.get_room(seat.room_id)
            room_score = 1 if room and room.open_scope == "ALL" else 0
            return (-score, -room_score, seat.seat_no)

        return sorted(seats, key=seat_score)


__all__ = ["AssistantService", "AgentReservationService"]
