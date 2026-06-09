import { describe, expect, it } from 'vitest'

import type { ReservationItem } from '../../shared/types/api'
import { buildRebookQuery, formatReservationRange } from './rebook'

const reservation: ReservationItem = {
  reservationId: 1,
  studentId: 1,
  seatId: 101,
  seatNo: 'A01',
  roomId: 10,
  roomName: '自习室A',
  campus: '主校区',
  building: '图书馆',
  roomNo: '301',
  startTime: '2026-05-01T18:00:00',
  endTime: '2026-05-01T20:00:00',
  status: 'CANCELLED_BY_STUDENT',
}

describe('rebook helpers', () => {
  it('builds seat search query from reservation time range', () => {
    expect(buildRebookQuery(reservation)).toEqual({
      date: '2026-05-01',
      startTime: '18:00',
      endTime: '20:00',
      preferredSeatId: '101',
    })
  })

  it('formats reservation range for compact display', () => {
    expect(formatReservationRange(reservation)).toBe('2026-05-01 18:00 - 20:00')
  })
})
