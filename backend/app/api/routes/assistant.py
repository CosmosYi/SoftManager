from __future__ import annotations

from fastapi import FastAPI, Header

from app.api.schemas import AgentReserveConfirmRequest, AgentReservePreviewRequest, ApiResponse, AssistantChatRequest
from app.api.route_context import RouteContext


def register_assistant_routes(app: FastAPI, context: RouteContext) -> None:
    @app.post("/api/assistant/chat", response_model=ApiResponse)
    def assistant_chat(
        payload: AssistantChatRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        user = context.current_user(authorization)
        return ApiResponse(data=context.assistant_service.chat(user.id, payload.message, payload.now))

    @app.post("/api/assistant/agent-reserve", response_model=ApiResponse)
    def assistant_agent_reserve(
        payload: AgentReservePreviewRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        user = context.current_user(authorization)
        return ApiResponse(data=context.agent_service.preview(user.id, payload.message, payload.now, payload.auto_confirm))

    @app.post("/api/assistant/agent-reserve/confirm", response_model=ApiResponse)
    def assistant_agent_reserve_confirm(
        payload: AgentReserveConfirmRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> ApiResponse:
        user = context.current_user(authorization)
        return ApiResponse(
            message="预约成功",
            data=context.agent_service.confirm(
                user.id,
                {
                    "seatId": payload.seat_id,
                    "date": payload.reservation_date.isoformat(),
                    "startTime": payload.start_time.strftime("%H:%M"),
                    "endTime": payload.end_time.strftime("%H:%M"),
                },
            ),
        )
