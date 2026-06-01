import { beforeEach, describe, expect, it, vi } from 'vitest'

const request = vi.hoisted(() => vi.fn())

vi.mock('./http', () => ({
  request,
}))

const { reservationApi } = await import('./reservations')

describe('reservationApi.searchSeats', () => {
  beforeEach(() => {
    request.mockReset()
  })

  it('sends the auth token when searching seats', async () => {
    await reservationApi.searchSeats('token-123', '2026-06-02', '18:00', '20:00', true, false)

    expect(request).toHaveBeenCalledWith('/api/seats/search', {
      token: 'token-123',
      query: {
        date: '2026-06-02',
        start_time: '18:00:00',
        end_time: '20:00:00',
        near_power: true,
        near_window: undefined,
        campus: undefined,
        room_id: undefined,
      },
    })
  })

  it('passes campus and room filters to the search endpoint', () => {
    reservationApi.searchSeats('token', '2026-06-02', '18:00', '20:00', false, false, '主校区', 20)

    expect(request).toHaveBeenCalledWith('/api/seats/search', {
      token: 'token',
      query: {
        date: '2026-06-02',
        start_time: '18:00:00',
        end_time: '20:00:00',
        near_power: undefined,
        near_window: undefined,
        campus: '主校区',
        room_id: 20,
      },
    })
  })
})
