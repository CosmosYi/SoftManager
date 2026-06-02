import type {
  AdminReservationItem,
  AdminReservationPayload,
  AuditLogItem,
  CreateUserPayload,
  NotificationItem,
  PageResponse,
  RbacRoleItem,
  ReservationItem,
  OpeningRuleAdminItem,
  RoomFormPayload,
  RoomItem,
  SeatAdminItem,
  SeatFormPayload,
  SignCodeItem,
  StatusChangePayload,
  UserAdminItem,
  ViolationItem,
} from '../types/api'
import { request } from './http'

export const adminApi = {
  listRooms: (token: string) => request<RoomItem[]>('/api/admin/rooms', { token }),
  createRoom: (token: string, payload: RoomFormPayload) =>
    request<RoomItem>('/api/admin/rooms', { method: 'POST', token, body: payload }),
  updateRoom: (token: string, roomId: number, payload: RoomFormPayload) =>
    request<RoomItem>(`/api/admin/rooms/${roomId}`, { method: 'PUT', token, body: payload }),
  updateRoomStatus: (token: string, roomId: number, payload: StatusChangePayload) =>
    request<RoomItem>(`/api/admin/rooms/${roomId}/status`, { method: 'POST', token, body: payload }),
  listSeats: (token: string) => request<SeatAdminItem[]>('/api/admin/seats', { token }),
  listOpeningRules: (token: string) => request<OpeningRuleAdminItem[]>('/api/admin/opening-rules', { token }),
  updateOpeningRule: (token: string, roomId: number, payload: { openStart: string; openEnd: string; status: string }) =>
    request<OpeningRuleAdminItem>(`/api/admin/opening-rules/${roomId}`, {
      method: 'PUT',
      token,
      body: payload,
    }),
  createSeat: (token: string, payload: SeatFormPayload) =>
    request<SeatAdminItem>('/api/admin/seats', { method: 'POST', token, body: payload }),
  updateSeat: (token: string, seatId: number, payload: SeatFormPayload) =>
    request<SeatAdminItem>(`/api/admin/seats/${seatId}`, { method: 'PUT', token, body: payload }),
  updateSeatStatus: (token: string, seatId: number, payload: StatusChangePayload) =>
    request<SeatAdminItem>(`/api/admin/seats/${seatId}/status`, { method: 'POST', token, body: payload }),
  listParameters: (token: string) => request<Record<string, string>>('/api/admin/parameters', { token }),
  updateParameter: (token: string, key: string, value: string) =>
    request<Record<string, string>>(`/api/admin/parameters/${key}`, { method: 'PUT', token, body: { value } }),
  listAdminReservations: (token: string, page = 1, pageSize = 20) =>
    request<PageResponse<AdminReservationItem>>('/api/admin/reservations', {
      token,
      query: {
        page,
        page_size: pageSize,
      },
    }),
  createAdminReservation: (token: string, payload: AdminReservationPayload) =>
    request<AdminReservationItem>('/api/admin/reservations', { method: 'POST', token, body: payload }),
  cancelAdminReservation: (token: string, reservationId: number) =>
    request<AdminReservationItem>(`/api/admin/reservations/${reservationId}/cancel`, { method: 'POST', token }),
  generateSignCode: (token: string, roomId: number, date: string) =>
    request<SignCodeItem>('/api/admin/sign-codes', {
      method: 'POST',
      token,
      body: { roomId, date },
    }),
  listNotifications: (token: string, receiverId?: number, type?: string) =>
    request<NotificationItem[]>('/api/admin/notifications', {
      token,
      query: {
        receiver_id: receiverId,
        type,
      },
    }),
  listAuditLogs: (token: string, actorId?: number, action?: string, page = 1, pageSize = 20) =>
    request<PageResponse<AuditLogItem>>('/api/admin/audit-logs', {
      token,
      query: {
        actor_id: actorId,
        action,
        page,
        page_size: pageSize,
      },
    }),
  runAutoCancel: (token: string, now: string) =>
    request<ReservationItem[]>('/api/admin/tasks/auto-cancel', {
      method: 'POST',
      token,
      body: { now },
    }),
  listViolations: (token: string, page = 1, pageSize = 20) =>
    request<PageResponse<ViolationItem>>('/api/admin/violations', {
      token,
      query: {
        page,
        page_size: pageSize,
      },
    }),
  listRoles: (token: string) => request<RbacRoleItem[]>('/api/admin/rbac/roles', { token }),
  updateRolePermissions: (token: string, role: string, permissions: string[]) =>
    request<RbacRoleItem>(`/api/admin/rbac/roles/${role}/permissions`, {
      method: 'PUT',
      token,
      body: { permissions },
    }),
  updateUserRoles: (token: string, userId: number, roles: string[]) =>
    request<{ userId: number; username: string; roles: string[] }>(`/api/admin/rbac/users/${userId}/roles`, {
      method: 'PUT',
      token,
      body: { roles },
    }),
  listUsers: (token: string) => request<UserAdminItem[]>('/api/admin/users', { token }),
  createUser: (token: string, payload: CreateUserPayload) =>
    request<UserAdminItem>('/api/admin/users', {
      method: 'POST',
      token,
      body: payload,
    }),
  updateUser: (token: string, userId: number, payload: { departmentId: number; status: string; realName: string }) =>
    request<UserAdminItem>(`/api/admin/users/${userId}`, {
      method: 'PUT',
      token,
      body: payload,
    }),
}
