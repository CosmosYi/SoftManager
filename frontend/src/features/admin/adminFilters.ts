import type {
  AuditLogItem,
  OpeningRuleAdminItem,
  RoomItem,
  SeatAdminItem,
  UserAdminItem,
  ViolationItem,
} from '../../shared/types/api'

function normalize(value: unknown): string {
  return String(value ?? '').trim().toLowerCase()
}

function includesText(value: unknown, keyword: string): boolean {
  const normalizedKeyword = normalize(keyword)
  if (!normalizedKeyword) return true
  return normalize(value).includes(normalizedKeyword)
}

function matchesExact(value: unknown, expected: string): boolean {
  if (!expected) return true
  return String(value ?? '') === expected
}

function matchesBoolean(value: boolean, expected: string): boolean {
  if (!expected) return true
  return (expected === '1') === value
}

export function filterRooms(
  rooms: RoomItem[],
  filters: { keyword: string; campus: string; openScope: string; status: string },
): RoomItem[] {
  return rooms.filter((room) => {
    const keywordMatched = !normalize(filters.keyword) || [
      room.name,
      room.campus,
      room.building,
      room.roomNo,
      room.id,
      room.ownerDepartmentId,
    ].some((value) => includesText(value, filters.keyword))

    return (
      keywordMatched &&
      matchesExact(room.campus, filters.campus) &&
      matchesExact(room.openScope, filters.openScope) &&
      matchesExact(room.status, filters.status)
    )
  })
}

export function filterSeats(
  seats: SeatAdminItem[],
  filters: { roomId: number | null; keyword: string; nearPower: string; nearWindow: string; status: string },
): SeatAdminItem[] {
  return seats.filter((seat) => {
    const roomMatched = filters.roomId == null || seat.roomId === filters.roomId
    const keywordMatched = !normalize(filters.keyword) || [
      seat.seatNo,
      seat.id,
      seat.roomId,
    ].some((value) => includesText(value, filters.keyword))

    return (
      roomMatched &&
      keywordMatched &&
      matchesBoolean(seat.nearPower, filters.nearPower) &&
      matchesBoolean(seat.nearWindow, filters.nearWindow) &&
      matchesExact(seat.status, filters.status)
    )
  })
}

export function filterUsers(
  users: UserAdminItem[],
  filters: { keyword: string; role: string; userType: string; status: string },
): UserAdminItem[] {
  return users.filter((user) => {
    const keywordMatched = !normalize(filters.keyword) || [
      user.username,
      user.realName,
      user.id,
      user.departmentId,
    ].some((value) => includesText(value, filters.keyword))

    const roleMatched = !filters.role || user.roles.includes(filters.role)

    return (
      keywordMatched &&
      roleMatched &&
      matchesExact(user.userType, filters.userType) &&
      matchesExact(user.status, filters.status)
    )
  })
}

export function filterOpeningRules(
  rules: OpeningRuleAdminItem[],
  filters: { keyword: string; status: string },
): OpeningRuleAdminItem[] {
  return rules.filter((rule) => {
    const keywordMatched = !normalize(filters.keyword) || [
      rule.roomId,
      rule.roomName,
      rule.openStart,
      rule.openEnd,
    ].some((value) => includesText(value, filters.keyword))

    return keywordMatched && matchesExact(rule.status, filters.status)
  })
}

export function filterViolations(
  violations: ViolationItem[],
  filters: { studentId: number | null; violationType: string; keyword: string },
): ViolationItem[] {
  return violations.filter((violation) => {
    const studentMatched = filters.studentId == null || violation.studentId === filters.studentId
    const typeMatched = matchesExact(violation.violationType, filters.violationType)
    const keywordMatched = !normalize(filters.keyword) || [
      violation.id,
      violation.reservationId,
      violation.description,
      violation.occurredAt,
    ].some((value) => includesText(value, filters.keyword))

    return studentMatched && typeMatched && keywordMatched
  })
}

export function filterAuditLogs(
  logs: AuditLogItem[],
  filters: { actorId: number | null; action: string; keyword: string },
): AuditLogItem[] {
  return logs.filter((log) => {
    const actorMatched = filters.actorId == null || log.actorId === filters.actorId
    const actionMatched = matchesExact(log.action, filters.action)
    const keywordMatched = !normalize(filters.keyword) || [
      log.targetType,
      log.targetId,
      log.detail,
      log.createdAt,
    ].some((value) => includesText(value, filters.keyword))

    return actorMatched && actionMatched && keywordMatched
  })
}
