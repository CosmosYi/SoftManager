// @vitest-environment jsdom

import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'

import StudentAssistantPage from './StudentAssistantPage.vue'
import { useAuthStore } from '../../auth/store'

const {
  assistantChat,
  agentReservePreview,
  agentReserveConfirm,
} = vi.hoisted(() => ({
  assistantChat: vi.fn(),
  agentReservePreview: vi.fn(),
  agentReserveConfirm: vi.fn(),
}))

vi.mock('../../assistant/api', () => ({
  assistantApi: {
    assistantChat,
    agentReservePreview,
    agentReserveConfirm,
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
  auth.token = 'test-token'

  return mount(StudentAssistantPage, {
    global: {
      plugins: [pinia],
    },
  })
}

describe('StudentAssistantPage', () => {
  it('shows an inline loading hint while chat submission is pending', async () => {
    const pending = deferred<{ intent: string; reply: string }>()
    assistantChat.mockReturnValueOnce(pending.promise)

    const wrapper = mountView()
    const sections = wrapper.findAll('section.panel')
    const chatSection = sections[0]

    await chatSection.find('button').trigger('click')
    await wrapper.vm.$nextTick()

    expect(chatSection.text()).toContain('智能助手正在处理中...')
    expect(chatSection.find('.status-spinner').exists()).toBe(true)
    expect(chatSection.find('button').text()).toContain('发送中...')
    expect(chatSection.find('input').attributes('disabled')).toBeDefined()

    pending.resolve({ intent: 'chat', reply: 'ok' })
  })

  it('shows an inline loading hint while agent plan generation is pending', async () => {
    const pending = deferred<{
      intent: string
      reply: string
      confirmationRequired: boolean
      autoConfirmed: boolean
    }>()
    agentReservePreview.mockReturnValueOnce(pending.promise)

    const wrapper = mountView()
    const sections = wrapper.findAll('section.panel')
    const agentSection = sections[1]
    const inputs = agentSection.findAll('input')

    await agentSection.find('button').trigger('click')
    await wrapper.vm.$nextTick()

    expect(agentSection.text()).toContain('正在生成预约方案...')
    expect(agentSection.find('.status-spinner').exists()).toBe(true)
    expect(agentSection.find('button').text()).toContain('生成中...')
    expect(inputs[0].attributes('disabled')).toBeDefined()
    expect(inputs[1].attributes('disabled')).toBeDefined()

    pending.resolve({
      intent: 'reserve',
      reply: 'ok',
      confirmationRequired: false,
      autoConfirmed: false,
    })
  })
})
