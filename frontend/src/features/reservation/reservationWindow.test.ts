import { describe, expect, it } from 'vitest'

import { isReservationDateDisabled, maxReservationDateString, todayString } from './reservationWindow'

const now = new Date(2026, 5, 2, 12, 0, 0)

describe('reservation window helpers', () => {
  it('formats today and max reservation dates as local date strings', () => {
    expect(todayString(now)).toBe('2026-06-02')
    expect(maxReservationDateString(now)).toBe('2026-06-03')
  })

  it('allows today and tomorrow only', () => {
    expect(isReservationDateDisabled(new Date(2026, 5, 1), now)).toBe(true)
    expect(isReservationDateDisabled(new Date(2026, 5, 2), now)).toBe(false)
    expect(isReservationDateDisabled(new Date(2026, 5, 3), now)).toBe(false)
    expect(isReservationDateDisabled(new Date(2026, 5, 4), now)).toBe(true)
  })
})
