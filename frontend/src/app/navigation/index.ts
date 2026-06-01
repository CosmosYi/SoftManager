import type { NavigationItem } from '../../shared/types/api'

const items: NavigationItem[] = [
  { label: '学生首页', description: '查看预约、签到和最近通知概览', to: '/student/dashboard', roles: ['student'], section: 'student' },
  { label: '座位查询', description: '按条件查找可预约座位', to: '/student/seats', roles: ['student'], section: 'student' },
  { label: '当前预约', description: '查看当前预约与历史记录', to: '/student/reservations', roles: ['student'], section: 'student' },
  { label: '站内通知', description: '查看预约提醒与迟到通知', to: '/student/notifications', roles: ['student'], section: 'student' },
  { label: '预约签到', description: '输入自习室动态编码签到', to: '/student/sign-in', roles: ['student'], section: 'student' },
  { label: '智能助手', description: '自然语言查询空座和今日预约', to: '/student/assistant', roles: ['student'], section: 'student' },
  { label: '自习室管理', description: '查看和维护自习室信息', to: '/admin/rooms', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '开放规则', description: '维护自习室开放时间与状态', to: '/admin/opening-rules', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '座位管理', description: '查看和维护座位信息', to: '/admin/seats', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '预约管理', description: '查看预约记录并处理代预约和取消', to: '/admin/reservations', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '统计看板', description: '查看预约率、签到率和违约率', to: '/admin/stats', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '通知管理', description: '查看预约提醒和迟到通知记录', to: '/admin/notifications', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '审计日志', description: '查看关键管理动作和系统执行轨迹', to: '/admin/audit-logs', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '违约记录', description: '生成签到码与处理未签到', to: '/admin/violations', roles: ['admin', 'sysadmin'], section: 'admin' },
  { label: '权限管理', description: '维护角色权限和用户角色', to: '/admin/rbac', roles: ['sysadmin'], section: 'admin' },
  { label: '用户管理', description: '维护用户状态与院系信息', to: '/admin/users', roles: ['sysadmin'], section: 'admin' },
  { label: '系统参数', description: '维护最大预约时长等参数', to: '/admin/parameters', roles: ['sysadmin'], section: 'admin' },
]

export function buildNavigationItems(roles: string[]): NavigationItem[] {
  return items.filter((item) => item.roles.some((role) => roles.includes(role)))
}

export function getDefaultRoute(roles: string[]): string {
  if (roles.includes('sysadmin') || roles.includes('admin')) {
    return '/admin/rooms'
  }
  return '/student/dashboard'
}
