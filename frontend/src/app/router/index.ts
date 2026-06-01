import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { getDefaultRoute } from '../navigation'
import LoginPage from '../../modules/auth/pages/LoginPage.vue'

export const appRoutes: RouteRecordRaw[] = [
  { path: '/', redirect: '/login' },
  { path: '/login', name: 'login', component: LoginPage },
  {
    path: '/student/dashboard',
    name: 'student-dashboard',
    component: () => import('../../modules/student/pages/StudentDashboardPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/seats',
    name: 'student-seats',
    component: () => import('../../modules/student/pages/StudentSeatsPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/reservations',
    name: 'student-reservations',
    component: () => import('../../modules/student/pages/StudentReservationsPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/notifications',
    name: 'student-notifications',
    component: () => import('../../modules/student/pages/StudentNotificationsPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/assistant',
    name: 'student-assistant',
    component: () => import('../../modules/student/pages/StudentAssistantPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/sign-in',
    name: 'student-sign-in',
    component: () => import('../../modules/student/pages/StudentSignInPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/admin/rooms',
    name: 'admin-rooms',
    component: () => import('../../modules/admin/pages/AdminRoomsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/opening-rules',
    name: 'admin-opening-rules',
    component: () => import('../../modules/admin/pages/AdminOpeningRulesPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/notifications',
    name: 'admin-notifications',
    component: () => import('../../modules/admin/pages/AdminNotificationsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/reservations',
    name: 'admin-reservations',
    component: () => import('../../modules/admin/pages/AdminReservationsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/stats',
    name: 'admin-stats',
    component: () => import('../../modules/admin/pages/AdminStatsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/audit-logs',
    name: 'admin-audit-logs',
    component: () => import('../../modules/admin/pages/AdminAuditLogsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/seats',
    name: 'admin-seats',
    component: () => import('../../modules/admin/pages/AdminSeatsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/violations',
    name: 'admin-violations',
    component: () => import('../../modules/admin/pages/AdminViolationsPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/sign-codes',
    name: 'admin-sign-codes',
    component: () => import('../../modules/admin/pages/AdminSignCodesPage.vue'),
    meta: { roles: ['admin', 'sysadmin'] },
  },
  {
    path: '/admin/parameters',
    name: 'admin-parameters',
    component: () => import('../../modules/admin/pages/AdminParametersPage.vue'),
    meta: { roles: ['sysadmin'] },
  },
  {
    path: '/admin/rbac',
    name: 'admin-rbac',
    component: () => import('../../modules/admin/pages/AdminRbacPage.vue'),
    meta: { roles: ['sysadmin'] },
  },
  {
    path: '/admin/users',
    name: 'admin-users',
    component: () => import('../../modules/admin/pages/AdminUsersPage.vue'),
    meta: { roles: ['sysadmin'] },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes: appRoutes,
})

router.beforeEach((to) => {
  const raw = localStorage.getItem('seat-auth')
  const auth = raw ? JSON.parse(raw) as { token: string; roles: string[] } : null

  if (to.name === 'login') {
    if (auth?.token) {
      return getDefaultRoute(auth.roles)
    }
    return true
  }

  if (!auth?.token) {
    return '/login'
  }

  const requiredRoles = (to.meta.roles as string[] | undefined) ?? []
  if (requiredRoles.length > 0 && !requiredRoles.some((role) => auth.roles.includes(role))) {
    return getDefaultRoute(auth.roles)
  }

  return true
})

export default router
