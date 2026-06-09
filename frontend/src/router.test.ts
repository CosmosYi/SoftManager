// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'

import { appRoutes } from './app/router'
import { AUTH_STORAGE_KEY, readStoredAuth } from './modules/auth/storage'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('router code splitting', () => {
  it('loads protected pages lazily', () => {
    const protectedRoutes = appRoutes.filter((route) => route.path !== '/' && route.path !== '/login')

    expect(protectedRoutes.length).toBeGreaterThan(0)
    expect(protectedRoutes.every((route) => typeof route.component === 'function')).toBe(true)
  })

  it('clears malformed stored auth instead of throwing during route checks', () => {
    const values = new Map<string, string>([[AUTH_STORAGE_KEY, '{bad json']])
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
      removeItem: (key: string) => values.delete(key),
    })

    expect(readStoredAuth()).toBeNull()
    expect(values.has(AUTH_STORAGE_KEY)).toBe(false)
  })
})
