import type { CreateUserPayload, RoomFormPayload } from '../../shared/types/api'

const UNSAFE_MARKERS = ['<script', '<img', '<svg', 'javascript:', 'onerror=', 'onload=']

function hasUnsafeText(value: string): boolean {
  const lowered = value.toLowerCase()
  return UNSAFE_MARKERS.some((marker) => lowered.includes(marker))
}

export function validateRoomForm(payload: Partial<RoomFormPayload>): string[] {
  const errors: string[] = []
  const name = payload.name?.trim() ?? ''
  const campus = payload.campus?.trim() ?? ''
  const building = payload.building?.trim() ?? ''
  const roomNo = payload.roomNo?.trim() ?? ''

  if (!name) errors.push('名称不能为空')
  if (name.length > 128) errors.push('名称长度不能超过 128')
  if (hasUnsafeText(name)) errors.push('名称包含不安全内容')
  if (!campus) errors.push('校区不能为空')
  if (!building) errors.push('楼栋不能为空')
  if (!roomNo) errors.push('房间号不能为空')
  if (payload.openStart && payload.openEnd && payload.openStart >= payload.openEnd) {
    errors.push('开放结束时间必须晚于开始时间')
  }

  return errors
}

export function validateUserCreateForm(payload: CreateUserPayload): string[] {
  const errors: string[] = []
  if (payload.username.trim().length < 3) errors.push('用户名长度不能少于 3')
  if (payload.password.length < 6) errors.push('初始密码长度不能少于 6 位')
  if (!payload.realName.trim()) errors.push('姓名不能为空')
  if (payload.roles.filter(Boolean).length === 0) errors.push('至少指定一个角色')
  return errors
}
