import { describe, expect, it } from 'vitest'

import { addDays, formatDateInput, formatDateTimeLocalInput } from './date'

describe('date input helpers', () => {
  it('formats date inputs using local date parts', () => {
    const value = new Date(2026, 5, 9, 8, 7)

    expect(formatDateInput(value)).toBe('2026-06-09')
    expect(formatDateTimeLocalInput(value)).toBe('2026-06-09T08:07')
  })

  it('adds calendar days', () => {
    expect(formatDateInput(addDays(new Date(2026, 5, 9), 1))).toBe('2026-06-10')
  })
})
