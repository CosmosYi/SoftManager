// @vitest-environment jsdom

import { flushPromises, shallowMount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'
import ElementPlus from 'element-plus'

import StudentDashboardPage from './StudentDashboardPage.vue'
import { useAuthStore } from '../../auth/store'

const {
  currentReservations,
  historyReservations,
  notifications,
  statsDashboard,
} = vi.hoisted(() => ({
  currentReservations: vi.fn(),
  historyReservations: vi.fn(),
  notifications: vi.fn(),
  statsDashboard: vi.fn(),
}))

vi.mock('../api', () => ({
  reservationApi: {
    currentReservations,
    historyReservations,
    notifications,
    statsDashboard,
  },
}))

function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)

  const auth = useAuthStore()
  auth.token = 'student-token'

  currentReservations.mockResolvedValue([])
  historyReservations.mockResolvedValue([])
  notifications.mockResolvedValue([])
  statsDashboard.mockResolvedValue({
    totalSeats: 10,
    occupiedSeats: 2,
    availableSeats: 8,
    reservationRate: 20,
    violationRate: 0,
    dailyReservations: [],
    roomUsage: [],
  })

  return shallowMount(StudentDashboardPage, {
    global: {
      plugins: [pinia, ElementPlus],
      stubs: {
        PageHeader: true,
      },
      mocks: {
        $router: { push: vi.fn() },
      },
    },
  })
}

describe('StudentDashboardPage', () => {
  it('does not request chart stats while the dashboard widget is hidden', async () => {
    mountView()
    await flushPromises()

    expect(currentReservations).toHaveBeenCalledTimes(1)
    expect(historyReservations).toHaveBeenCalledTimes(1)
    expect(notifications).toHaveBeenCalledTimes(1)
    expect(statsDashboard).not.toHaveBeenCalled()
  })
})
