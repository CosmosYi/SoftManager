import { describe, expect, it } from 'vitest'

import { resolveApiBaseUrl } from './http'

describe('resolveApiBaseUrl', () => {
  it('uses the current origin when no env override is configured', () => {
    expect(resolveApiBaseUrl('')).toBe(window.location.origin)
  })

  it('prefers the explicit env override when provided', () => {
    expect(resolveApiBaseUrl('http://127.0.0.1:8001')).toBe('http://127.0.0.1:8001')
  })
})
