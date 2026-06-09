from datetime import datetime

from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.seed import seed_repository
from app.modules.assistant.service import AgentReservationService, AssistantService
from app.modules.reservation.service import ReservationService


def make_services() -> tuple[ReservationService, AssistantService, AgentReservationService]:
    repo = InMemoryRepository()
    seed_repository(repo)
    return ReservationService(repo), AssistantService(repo), AgentReservationService(repo)


def test_assistant_searches_window_seats() -> None:
    _, assistant, _ = make_services()

    result = assistant.chat(
        student_id=1,
        message="帮我找靠窗的座位",
        now=datetime(2099, 5, 1, 12, 0),
    )

    assert result["intent"] == "SEARCH_AVAILABLE_SEATS"
    assert result["seats"][0]["nearWindow"] is True


def test_assistant_can_query_today_reservations() -> None:
    reservation_service, assistant, _ = make_services()
    reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )

    result = assistant.chat(
        student_id=1,
        message="我今天定了哪里的座位",
        now=datetime(2099, 5, 1, 13, 0),
    )

    assert result["intent"] == "QUERY_MY_RESERVATION"
    assert result["reservations"][0]["seatId"] == 101


def test_assistant_keyword_fallback_uses_upcoming_evening_window() -> None:
    _, assistant, _ = make_services()

    result = assistant.chat(
        student_id=1,
        message="今天晚上还有空座吗",
        now=datetime(2099, 5, 1, 20, 1),
    )

    assert result["intent"] == "SEARCH_AVAILABLE_SEATS"
    assert result["parser"] == "rule"
    assert len(result["seats"]) >= 1
    assert result["seats"][0]["startTime"] == "2099-05-01T20:01:00"
    assert result["seats"][0]["endTime"] == "2099-05-01T22:00:00"


def test_agent_auto_reservation_returns_confirmation_plan_by_default() -> None:
    _, _, agent = make_services()

    result = agent.preview(
        student_id=1,
        message="帮我明天晚上约一个有插座的靠窗座位",
        now=datetime(2099, 5, 1, 12, 0),
        auto_confirm=False,
    )

    assert result["intent"] == "AGENT_AUTO_RESERVE"
    assert result["confirmationRequired"] is True
    assert result["autoConfirmed"] is False
    assert result["recommendedSeat"]["nearPower"] is True
    assert result["recommendedSeat"]["nearWindow"] is True
    assert result["confirmationPayload"]["seatId"] == result["recommendedSeat"]["seatId"]


def test_agent_auto_reservation_can_auto_confirm_when_single_candidate() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    reservation_service = ReservationService(repo)
    agent = AgentReservationService(repo, reservation_service=reservation_service)
    start_at = datetime(2099, 5, 2, 18, 0)
    end_at = datetime(2099, 5, 2, 22, 0)
    candidates = reservation_service.search_available_seats(
        student_id=1,
        start_at=start_at,
        end_at=end_at,
        near_power=True,
        near_window=True,
    )
    other_students = [2, 3, 4]
    for i, seat in enumerate(candidates[1:]):
        reservation_service.create_reservation(
            student_id=other_students[i],
            seat_id=seat.id,
            start_at=start_at,
            end_at=end_at,
        )

    result = agent.preview(
        student_id=1,
        message="帮我明天晚上约一个有插座的靠窗座位",
        now=datetime(2099, 5, 1, 12, 0),
        auto_confirm=True,
    )

    assert result["autoConfirmed"] is True
    assert result["confirmationRequired"] is False
    assert result["reservation"]["seatId"] == result["recommendedSeat"]["seatId"]


def test_agent_auto_reservation_confirm_creates_reservation() -> None:
    reservation_service, _, agent = make_services()

    plan = agent.preview(
        student_id=1,
        message="帮我明天晚上约一个有插座的靠窗座位",
        now=datetime(2099, 5, 1, 12, 0),
        auto_confirm=False,
    )

    reservation = agent.confirm(student_id=1, payload=plan["confirmationPayload"])

    assert reservation["seatId"] == plan["recommendedSeat"]["seatId"]
    assert reservation["status"] == "PENDING_SIGN_IN"
    history = reservation_service.list_reservation_history(1)
    assert history[-1].seat_id == reservation["seatId"]


def test_assistant_prefers_llm_provider_when_available() -> None:
    class FakeProvider:
        def parse_assistant_message(self, message: str, now: datetime):
            return {
                "action": "SEARCH_AVAILABLE_SEATS",
                "startAt": "2099-05-02T18:00:00",
                "endAt": "2099-05-02T22:00:00",
                "nearPower": True,
                "nearWindow": True,
                "reply": "已按你的自然语言偏好解析完成。",
            }

        def parse_agent_request(self, message: str, now: datetime):
            return None

    repo = InMemoryRepository()
    seed_repository(repo)
    assistant = AssistantService(repo, intent_provider=FakeProvider())

    result = assistant.chat(
        student_id=1,
        message="随便说一句自然语言",
        now=datetime(2099, 5, 1, 12, 0),
    )

    assert result["parser"] == "llm"
    assert result["reply"] == "已按你的自然语言偏好解析完成。"
    assert result["seats"][0]["nearPower"] is True
    assert result["seats"][0]["nearWindow"] is True


def test_assistant_normalizes_past_llm_evening_window_to_upcoming_time() -> None:
    class FakeProvider:
        def parse_assistant_message(self, message: str, now: datetime):
            return {
                "action": "SEARCH_AVAILABLE_SEATS",
                "startAt": "2099-05-01T18:00:00",
                "endAt": "2099-05-01T22:00:00",
                "nearPower": False,
                "nearWindow": False,
                "reply": "为你查今晚的空座。",
            }

        def parse_agent_request(self, message: str, now: datetime):
            return None

    repo = InMemoryRepository()
    seed_repository(repo)
    assistant = AssistantService(repo, intent_provider=FakeProvider())

    result = assistant.chat(
        student_id=1,
        message="今天晚上还有空座吗",
        now=datetime(2099, 5, 1, 20, 1),
    )

    assert result["parser"] == "llm"
    assert result["seats"][0]["startTime"] == "2099-05-01T20:01:00"
    assert result["seats"][0]["endTime"] == "2099-05-01T22:00:00"


def test_agent_preview_falls_back_to_rules_when_provider_fails() -> None:
    class BrokenProvider:
        def parse_assistant_message(self, message: str, now: datetime):
            raise RuntimeError("boom")

        def parse_agent_request(self, message: str, now: datetime):
            raise RuntimeError("boom")

    repo = InMemoryRepository()
    seed_repository(repo)
    agent = AgentReservationService(repo, intent_provider=BrokenProvider())

    result = agent.preview(
        student_id=1,
        message="帮我明天晚上约一个有插座的靠窗座位",
        now=datetime(2099, 5, 1, 12, 0),
        auto_confirm=False,
    )

    assert result["parser"] == "rule"
    assert result["recommendedSeat"]["nearPower"] is True
    assert result["recommendedSeat"]["nearWindow"] is True


def test_agent_service_reuses_injected_reservation_service() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    reservation_service = ReservationService(repo)

    agent = AgentReservationService(repo, reservation_service=reservation_service)

    assert agent.reservation_service is reservation_service
