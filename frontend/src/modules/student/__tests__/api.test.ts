import { beforeEach, describe, expect, it, vi } from 'vitest'

const request = vi.fn()

vi.mock('../../../shared/api/http', () => ({
  request,
}))

describe('reservationApi.searchSeats', () => {
  beforeEach(() => {
    request.mockReset()
  })

  it('sends the auth token when searching seats', async () => {
    const { reservationApi } = await import('../api')

    await reservationApi.searchSeats('token-123', '2026-05-01', '18:00', '20:00', true, false)

    expect(request).toHaveBeenCalledWith('/api/seats/search', {
      token: 'token-123',
      query: {
        date: '2026-05-01',
        start_time: '18:00:00',
        end_time: '20:00:00',
        near_power: true,
        near_window: undefined,
      },
    })
  })
})
