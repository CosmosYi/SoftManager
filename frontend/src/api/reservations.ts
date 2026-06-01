import type { NotificationItem, ReservationItem, SeatSearchItem } from '../types/api'
import { request } from './http'

export const reservationApi = {
  searchSeats: (
    token: string,
    date: string,
    startTime: string,
    endTime: string,
    nearPower: boolean,
    nearWindow: boolean,
    campus?: string,
    roomId?: number,
  ) => {
    // 确保时间格式包含秒数 (HH:mm:ss)
    const normalizeTime = (time: string) => time.length === 5 ? `${time}:00` : time
    return request<SeatSearchItem[]>('/api/seats/search', {
      token,
      query: {
        date,
        start_time: normalizeTime(startTime),
        end_time: normalizeTime(endTime),
        near_power: nearPower || undefined,
        near_window: nearWindow || undefined,
        campus,
        room_id: roomId,
      },
    })
  },
  createReservation: (
    token: string,
    payload: { seatId: number; date: string; startTime: string; endTime: string },
  ) => {
    // 确保时间格式包含秒数 (HH:mm:ss)
    const normalizeTime = (time: string) => time.length === 5 ? `${time}:00` : time
    return request<ReservationItem>('/api/reservations', {
      method: 'POST',
      token,
      body: {
        seatId: payload.seatId,
        date: payload.date,
        startTime: normalizeTime(payload.startTime),
        endTime: normalizeTime(payload.endTime),
      },
    })
  },
  currentReservations: (token: string) => request<ReservationItem[]>('/api/reservations/current', { token }),
  historyReservations: (token: string) => request<ReservationItem[]>('/api/reservations/history', { token }),
  cancelReservation: (token: string, reservationId: number) =>
    request<ReservationItem>(`/api/reservations/${reservationId}/cancel`, { method: 'POST', token }),
  signIn: (token: string, reservationId: number, code: string) =>
    request<ReservationItem>(`/api/reservations/${reservationId}/sign-in`, {
      method: 'POST',
      token,
      body: { code },
    }),
  notifications: (token: string) => request<NotificationItem[]>('/api/notifications', { token }),
  statsDashboard: (token: string) => request<{
    totalSeats: number
    occupiedSeats: number
    availableSeats: number
    reservationRate: number
    signInRate: number
    violationRate: number
    dailyReservations: Array<{ date: string; count: number }>
    roomUsage: Array<{ name: string; value: number }>
  }>('/api/stats/dashboard', { token }),
}
