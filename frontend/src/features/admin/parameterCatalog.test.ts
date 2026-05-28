import { describe, expect, it } from 'vitest'

import { getParameterMeta, groupParameterEntries, isBooleanParameter } from './parameterCatalog'

describe('parameter catalog', () => {
  it('groups known parameters into meaningful sections', () => {
    const groups = groupParameterEntries({
      max_reservation_hours: '4',
      remind_before_minutes: '15',
      agent_auto_reserve_enabled: '1',
    })

    expect(groups.some((group) => group.key === 'reservation')).toBe(true)
    expect(groups.some((group) => group.key === 'notification')).toBe(true)
    expect(groups.some((group) => group.key === 'agent')).toBe(true)
  })

  it('falls back unknown parameters into misc group', () => {
    const meta = getParameterMeta('custom_param')

    expect(meta.group).toBe('misc')
    expect(meta.kind).toBe('text')
  })

  it('marks agent switches as boolean parameters', () => {
    const meta = getParameterMeta('agent_auto_reserve_enabled')

    expect(isBooleanParameter(meta)).toBe(true)
  })
})
