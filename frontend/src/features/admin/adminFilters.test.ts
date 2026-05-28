import { describe, expect, it } from 'vitest'

import {
  filterAuditLogs,
  filterOpeningRules,
  filterRooms,
  filterSeats,
  filterUsers,
  filterViolations,
} from './adminFilters'

describe('adminFilters', () => {
  it('filters rooms by keyword, campus, scope, and status', () => {
    const rooms = [
      { id: 1, name: '主楼 A101', campus: '主校区', building: '主楼', roomNo: '101', openScope: 'ALL', status: 'ENABLED' },
      { id: 2, name: '实验楼 B201', campus: '西校区', building: '实验楼', roomNo: '201', openScope: 'DEPARTMENT', status: 'DISABLED' },
    ]

    const filtered = filterRooms(rooms, {
      keyword: '实验',
      campus: '西校区',
      openScope: 'DEPARTMENT',
      status: 'DISABLED',
    })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.id).toBe(2)
  })

  it('filters seats by room, keyword, booleans, and status', () => {
    const seats = [
      { id: 1, roomId: 10, seatNo: 'A-01', nearPower: true, nearWindow: false, status: 'ENABLED' },
      { id: 2, roomId: 11, seatNo: 'B-02', nearPower: false, nearWindow: true, status: 'DISABLED' },
    ]

    const filtered = filterSeats(seats, {
      roomId: 10,
      keyword: 'A-01',
      nearPower: '1',
      nearWindow: '',
      status: 'ENABLED',
    })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.id).toBe(1)
  })

  it('filters users by keyword, role, type, and status', () => {
    const users = [
      { id: 1, username: 'student001', realName: '张三', departmentId: 1, roles: ['student'], status: 'ENABLED', userType: 'STUDENT', creditScore: 100 },
      { id: 2, username: 'admin001', realName: '李四', departmentId: 2, roles: ['admin'], status: 'DISABLED', userType: 'ADMIN', creditScore: 100 },
    ]

    const filtered = filterUsers(users, {
      keyword: 'admin',
      role: 'admin',
      userType: 'ADMIN',
      status: 'DISABLED',
    })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.id).toBe(2)
  })

  it('filters opening rules by keyword and status', () => {
    const rules = [
      { roomId: 10, roomName: '主楼 A101', openStart: '08:00:00', openEnd: '22:00:00', status: 'ENABLED' },
      { roomId: 11, roomName: '实验楼 B201', openStart: '09:00:00', openEnd: '21:00:00', status: 'DISABLED' },
    ]

    const filtered = filterOpeningRules(rules, { keyword: '实验', status: 'DISABLED' })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.roomId).toBe(11)
  })

  it('filters violations by student, type, and keyword', () => {
    const violations = [
      { id: 1, studentId: 1, reservationId: 10, violationType: 'NO_SHOW', occurredAt: '2026-05-01T18:15:00', description: '未签到' },
      { id: 2, studentId: 2, reservationId: 11, violationType: 'LATE', occurredAt: '2026-05-01T18:20:00', description: '迟到' },
    ]

    const filtered = filterViolations(violations, { studentId: 1, violationType: 'NO_SHOW', keyword: '未签' })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.id).toBe(1)
  })

  it('filters audit logs by actor, action, and keyword', () => {
    const logs = [
      { id: 1, actorId: 1, action: 'ROOM_UPDATED', targetType: 'room', targetId: 10, detail: '更新自习室', createdAt: '2026-05-01T18:00:00' },
      { id: 2, actorId: 2, action: 'USER_UPDATED', targetType: 'user', targetId: 20, detail: '更新用户', createdAt: '2026-05-01T18:05:00' },
    ]

    const filtered = filterAuditLogs(logs, { actorId: 2, action: 'USER_UPDATED', keyword: '用户' })

    expect(filtered).toHaveLength(1)
    expect(filtered[0]?.id).toBe(2)
  })
})
