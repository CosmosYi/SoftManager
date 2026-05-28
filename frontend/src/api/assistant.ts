import type { AgentConfirmationPayload, AgentReservationPreview, AssistantChatResult, ReservationItem } from '../types/api'
import { request } from './http'

export const assistantApi = {
  assistantChat: (token: string, message: string) =>
    request<AssistantChatResult>('/api/assistant/chat', {
      method: 'POST',
      token,
      body: { message },
    }),
  agentReservePreview: (token: string, message: string, autoConfirm: boolean) =>
    request<AgentReservationPreview>('/api/assistant/agent-reserve', {
      method: 'POST',
      token,
      body: { message, autoConfirm },
    }),
  agentReserveConfirm: (token: string, payload: AgentConfirmationPayload) =>
    request<ReservationItem>('/api/assistant/agent-reserve/confirm', {
      method: 'POST',
      token,
      body: payload,
    }),
}
