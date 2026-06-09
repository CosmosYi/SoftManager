import type { ReservationItem } from '../../shared/types/api'

export function buildRebookQuery(item: ReservationItem): Record<string, string> {
  const start = new Date(item.startTime)
  const end = new Date(item.endTime)
  return {
    date: item.startTime.slice(0, 10),
    startTime: `${String(start.getHours()).padStart(2, '0')}:${String(start.getMinutes()).padStart(2, '0')}`,
    endTime: `${String(end.getHours()).padStart(2, '0')}:${String(end.getMinutes()).padStart(2, '0')}`,
    preferredSeatId: String(item.seatId),
  }
}

export function formatReservationRange(item: ReservationItem): string {
  return `${item.startTime.slice(0, 10)} ${item.startTime.slice(11, 16)} - ${item.endTime.slice(11, 16)}`
}
