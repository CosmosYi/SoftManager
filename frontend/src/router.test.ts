import { describe, expect, it } from 'vitest'

import { appRoutes } from './router'

describe('router code splitting', () => {
  it('loads protected pages lazily', () => {
    const protectedRoutes = appRoutes.filter((route) => route.path !== '/' && route.path !== '/login')

    expect(protectedRoutes.length).toBeGreaterThan(0)
    expect(protectedRoutes.every((route) => typeof route.component === 'function')).toBe(true)
  })
})
