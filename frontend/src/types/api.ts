export type Role = 'student' | 'admin' | 'sysadmin'

export type CurrentUser = {
  id: number
  username: string
  realName: string
  roles: string[]
  permissions: string[]
  creditScore: number
}

export type LoginResult = {
  accessToken: string
  user: CurrentUser
}

export type SystemTimeSnapshot = {
  currentTime: string
  timezone: string
}

export type SeatSearchItem = {
  seatId: number
  seatNo: string
  roomId: number
  roomName: string
  campus: string
  building: string
  roomNo: string
  nearPower: boolean
  nearWindow: boolean
}

export type ReservationItem = {
  reservationId: number
  studentId: number
  seatId: number
  seatNo: string
  roomId: number
  roomName: string
  campus: string
  building: string
  roomNo: string
  startTime: string
  endTime: string
  status: string
}

export type PageResponse<T> = {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
  has_next: boolean
  has_prev: boolean
}

export type AdminReservationItem = ReservationItem & {
  studentName: string
  username: string
}

export type AdminReservationPayload = {
  studentId: number
  seatId: number
  date: string
  startTime: string
  endTime: string
}

export type RoomItem = {
  id: number
  name: string
  campus: string
  building: string
  roomNo: string
  openScope: string
  ownerDepartmentId?: number
  status: string
  openStart?: string
  openEnd?: string
}

export type RoomFormPayload = {
  name: string
  campus: string
  building: string
  roomNo: string
  openScope: string
  ownerDepartmentId?: number
  status: string
  openStart?: string
  openEnd?: string
}

export type SeatAdminItem = {
  id: number
  roomId: number
  seatNo: string
  nearPower: boolean
  nearWindow: boolean
  status: string
}

export type SeatFormPayload = {
  roomId: number
  seatNo: string
  nearPower: boolean
  nearWindow: boolean
  status: string
}

export type StatusChangePayload = {
  status: string
}

export type OpeningRuleAdminItem = {
  roomId: number
  roomName: string
  openStart: string
  openEnd: string
  status: string
}

export type NotificationItem = {
  id: number
  receiverId: number
  reservationId: number
  type: string
  title: string
  content: string
  status: string
  createdAt: string
}

export type AuditLogItem = {
  id: number
  actorId: number
  action: string
  targetType: string
  targetId: number
  detail: string
  createdAt: string
}

export type UserAdminItem = {
  id: number
  username: string
  realName: string
  departmentId: number
  roles: string[]
  status: string
  userType: string
  creditScore: number
}

export type CreateUserPayload = {
  username: string
  password: string
  departmentId: number
  roles: string[]
  realName: string
  userType: string
  status: string
}

export type ViolationItem = {
  id: number
  studentId: number
  reservationId: number
  violationType: string
  occurredAt: string
  description: string
}

export type SignCodeItem = {
  id: number
  roomId: number
  date: string
  code: string
}

export type RbacRoleItem = {
  code: string
  permissions: string[]
}

export type AssistantSeatCandidate = SeatSearchItem & {
  startTime: string
  endTime: string
}

export type AssistantChatResult = {
  intent: string
  reply: string
  seats?: AssistantSeatCandidate[]
  reservations?: ReservationItem[]
}

export type AgentParsedIntent = {
  date: string
  startTime: string
  endTime: string
  nearPower: boolean
  nearWindow: boolean
}

export type AgentReservationPreview = {
  intent: string
  reply: string
  parsed?: AgentParsedIntent
  candidates?: AssistantSeatCandidate[]
  recommendedSeat?: AssistantSeatCandidate
  confirmationRequired: boolean
  autoConfirmed: boolean
  confirmationPayload?: AgentConfirmationPayload
  reservation?: ReservationItem | null
}

export type AgentConfirmationPayload = {
  seatId: number
  date: string
  startTime: string
  endTime: string
}

export type NavigationSection = 'student' | 'admin'

export type NavigationItem = {
  label: string
  description: string
  to: string
  roles: Role[]
  section: NavigationSection
}
