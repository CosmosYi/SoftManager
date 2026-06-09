import { describe, expect, it } from 'vitest'

import { buildNavigationItems, getDefaultRoute } from './app/navigation'

describe('navigation rules', () => {
  it('routes student users to the student dashboard page', () => {
    expect(getDefaultRoute(['student'])).toBe('/student/dashboard')
  })

  it('routes admin users to the admin room page', () => {
    expect(getDefaultRoute(['admin'])).toBe('/admin/rooms')
  })

  it('shows system settings only for sysadmin users', () => {
    const adminItems = buildNavigationItems(['admin'])
    const sysadminItems = buildNavigationItems(['sysadmin'])

    expect(adminItems.some((item) => item.to === '/admin/parameters')).toBe(false)
    expect(sysadminItems.some((item) => item.to === '/admin/parameters')).toBe(true)
    expect(sysadminItems.some((item) => item.to === '/admin/rbac')).toBe(true)
  })

  it('shows sign-in for students and violations for admins', () => {
    const studentItems = buildNavigationItems(['student'])
    const adminItems = buildNavigationItems(['admin'])
    const sysadminItems = buildNavigationItems(['sysadmin'])

    expect(studentItems.some((item) => item.to === '/student/dashboard')).toBe(true)
    expect(studentItems.some((item) => item.to === '/student/sign-in')).toBe(true)
    expect(studentItems.some((item) => item.to === '/student/notifications')).toBe(true)
    expect(studentItems.some((item) => item.to === '/student/assistant')).toBe(true)
    expect(adminItems.some((item) => item.to === '/admin/violations')).toBe(true)
    expect(adminItems.some((item) => item.to === '/admin/opening-rules')).toBe(true)
    expect(adminItems.some((item) => item.to === '/admin/notifications')).toBe(true)
    expect(adminItems.some((item) => item.to === '/admin/audit-logs')).toBe(true)
    expect(sysadminItems.some((item) => item.to === '/admin/users')).toBe(true)
  })

  it('keeps student and admin navigation groups separated', () => {
    const studentItems = buildNavigationItems(['student'])
    const sysadminItems = buildNavigationItems(['sysadmin'])

    expect(studentItems.every((item) => item.section === 'student')).toBe(true)
    expect(sysadminItems.some((item) => item.section === 'admin')).toBe(true)
  })
})
