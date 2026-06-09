// @vitest-environment jsdom

import { flushPromises, shallowMount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'

import AppShell from '../AppShell.vue'
import { useAuthStore } from '../../../modules/auth/store'

const { systemTime } = vi.hoisted(() => ({
  systemTime: vi.fn(),
}))

vi.mock('../../../shared/api/system', () => ({
  systemApi: {
    systemTime,
  },
}))

vi.mock('vue-router', () => ({
  RouterView: { template: '<div />' },
  useRoute: () => ({ path: '/student/dashboard' }),
  useRouter: () => ({ push: vi.fn() }),
  createRouter: () => ({ push: vi.fn(), beforeEach: vi.fn() }),
  createWebHistory: () => ({}),
}))

vi.mock('../../navigation', () => ({
  buildNavigationItems: () => [],
}))

function mountShell() {
  const pinia = createPinia()
  setActivePinia(pinia)

  const auth = useAuthStore()
  auth.realName = '测试学生'
  auth.roles = ['student']
  auth.creditScore = 100

  systemTime.mockResolvedValue({
    currentTime: '2026-05-01T12:34:56+08:00',
    timezone: 'Asia/Shanghai',
  })

  return shallowMount(AppShell, {
    global: {
      plugins: [pinia],
      stubs: {
        MobileNav: true,
        AssistantWidget: true,
      },
    },
  })
}

describe('AppShell', () => {
  it('shows the current system time in the header', async () => {
    const wrapper = mountShell()
    await flushPromises()

    expect(wrapper.text()).toContain('系统时间')
    expect(wrapper.text()).toContain('2026-05-01 12:34:56')
  })
})
