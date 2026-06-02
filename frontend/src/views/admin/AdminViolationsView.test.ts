// @vitest-environment jsdom

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import AdminViolationsView from './AdminViolationsView.vue'
import { useAuthStore } from '../../stores/auth'

const {
  generateSignCode,
  listViolations,
  runAutoCancel,
  messageError,
  messageSuccess,
} = vi.hoisted(() => ({
  generateSignCode: vi.fn(),
  listViolations: vi.fn(),
  runAutoCancel: vi.fn(),
  messageError: vi.fn(),
  messageSuccess: vi.fn(),
}))

vi.mock('../../api', () => ({
  api: {
    generateSignCode,
    listViolations,
    runAutoCancel,
  },
}))

vi.mock('element-plus', () => ({
  ElMessage: {
    error: messageError,
    success: messageSuccess,
  },
}))

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void
  const promise = new Promise<T>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)

  const auth = useAuthStore()
  auth.token = 'admin-token'

  listViolations.mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  })

  return mount(AdminViolationsView, {
    global: {
      plugins: [pinia],
      stubs: {
        PageHeader: { template: '<header><slot /><slot name="default" /></header>' },
        FeedbackBanner: { props: ['message'], template: '<div class="feedback">{{ message }}</div>' },
        'el-pagination': true,
      },
    },
  })
}

describe('AdminViolationsView', () => {
  beforeEach(() => {
    generateSignCode.mockReset()
    listViolations.mockReset()
    runAutoCancel.mockReset()
    messageError.mockReset()
    messageSuccess.mockReset()
  })

  it('shows progress and a clear success result when generating a sign code', async () => {
    const pending = deferred<{ id: number; roomId: number; date: string; code: string }>()
    generateSignCode.mockReturnValueOnce(pending.promise)

    const wrapper = mountView()
    await flushPromises()

    const signCodePanel = wrapper.findAll('section.panel')[0]
    const button = signCodePanel.find('button.primary-button')

    await button.trigger('click')
    await wrapper.vm.$nextTick()

    expect(button.text()).toContain('生成中')
    expect(button.attributes('disabled')).toBeDefined()

    pending.resolve({ id: 1, roomId: 10, date: '2026-06-02', code: '654321' })
    await flushPromises()

    expect(generateSignCode).toHaveBeenCalledWith('admin-token', 10, expect.any(String))
    expect(messageSuccess).toHaveBeenCalledWith('签到码生成成功')
    expect(signCodePanel.text()).toContain('签到编码：654321')
  })
})
