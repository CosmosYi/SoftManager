from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain import ENABLED


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: object | None = None


class AliasCompatibleModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)


class LoginRequest(BaseModel):
    username: str
    password: str


class CurrentUserItem(BaseModel):
    id: int
    username: str
    realName: str
    roles: list[str]
    permissions: list[str]
    creditScore: int = 100


class SeatSearchItem(BaseModel):
    seatId: int
    seatNo: str
    roomId: int
    roomName: str
    campus: str
    building: str
    roomNo: str
    nearPower: bool
    nearWindow: bool


class CreateReservationRequest(AliasCompatibleModel):
    student_id: int | None = Field(default=None, alias="studentId")
    seat_id: int = Field(alias="seatId")
    reservation_date: date = Field(alias="date")
    start_time: time = Field(alias="startTime")
    end_time: time = Field(alias="endTime")

    def start_at(self) -> datetime:
        return datetime.combine(self.reservation_date, self.start_time)

    def end_at(self) -> datetime:
        return datetime.combine(self.reservation_date, self.end_time)


class ReservationItem(BaseModel):
    reservationId: int
    studentId: int
    seatId: int
    seatNo: str
    roomId: int
    roomName: str
    campus: str
    building: str
    roomNo: str
    startTime: datetime
    endTime: datetime
    status: str


class AdminReservationItem(ReservationItem):
    studentName: str
    username: str


class RoomItem(BaseModel):
    id: int
    name: str
    campus: str
    building: str
    roomNo: str
    openScope: str
    ownerDepartmentId: int | None = None
    status: str
    openStart: str | None = None
    openEnd: str | None = None


class CreateRoomRequest(AliasCompatibleModel):
    name: str = Field(max_length=128)
    campus: str = Field(max_length=64)
    building: str = Field(max_length=64)
    room_no: str = Field(alias="roomNo", max_length=64)
    open_scope: str = Field(alias="openScope")
    owner_department_id: int | None = Field(default=None, alias="ownerDepartmentId")
    status: str = ENABLED
    open_start: str | None = Field(default=None, alias="openStart")
    open_end: str | None = Field(default=None, alias="openEnd")

    @field_validator("name", "campus", "building", "room_no")
    @classmethod
    def reject_unsafe_text(cls, value: str) -> str:
        lowered = value.lower()
        unsafe_markers = ("<script", "<img", "<svg", "javascript:", "onerror=", "onload=")
        if any(marker in lowered for marker in unsafe_markers):
            raise ValueError("文本包含不安全内容")
        return value


class SeatAdminItem(BaseModel):
    id: int
    roomId: int
    seatNo: str
    nearPower: bool
    nearWindow: bool
    status: str


class OpeningRuleAdminItem(BaseModel):
    roomId: int
    roomName: str
    openStart: time
    openEnd: time
    status: str


class CreateSeatRequest(AliasCompatibleModel):
    room_id: int = Field(alias="roomId")
    seat_no: str = Field(alias="seatNo")
    near_power: bool = Field(alias="nearPower")
    near_window: bool = Field(alias="nearWindow")
    status: str = ENABLED


class UpdateOpeningRuleRequest(AliasCompatibleModel):
    open_start: time = Field(alias="openStart")
    open_end: time = Field(alias="openEnd")
    status: str = ENABLED


class UpdateStatusRequest(BaseModel):
    status: str


class UpdateParameterRequest(BaseModel):
    value: str


class GenerateSignCodeRequest(AliasCompatibleModel):
    room_id: int = Field(alias="roomId")
    sign_date: date = Field(alias="date")


class SignInRequest(BaseModel):
    code: str
    now: datetime | None = None


class AutoCancelRequest(BaseModel):
    now: datetime | None = None


class SignCodeItem(BaseModel):
    id: int
    roomId: int
    date: date
    code: str


class ViolationItem(BaseModel):
    id: int
    studentId: int
    reservationId: int
    violationType: str
    occurredAt: datetime
    description: str


class NotificationItem(BaseModel):
    id: int
    receiverId: int
    reservationId: int
    type: str
    title: str
    content: str
    status: str
    createdAt: datetime


class AuditLogItem(BaseModel):
    id: int
    actorId: int
    action: str
    targetType: str
    targetId: int
    detail: str
    createdAt: datetime


class UpdateRolePermissionsRequest(BaseModel):
    permissions: list[str]


class UpdateUserRolesRequest(BaseModel):
    roles: list[str]


class UserAdminItem(BaseModel):
    id: int
    username: str
    realName: str
    departmentId: int
    roles: list[str]
    status: str
    userType: str
    creditScore: int = 100


class UpdateUserRequest(AliasCompatibleModel):
    department_id: int = Field(alias="departmentId")
    status: str
    real_name: str = Field(alias="realName")


class CreateUserRequest(AliasCompatibleModel):
    username: str
    password: str
    department_id: int = Field(alias="departmentId")
    roles: list[str]
    real_name: str = Field(alias="realName")
    user_type: str = Field(default="STUDENT", alias="userType")
    status: str = ENABLED


class AssistantChatRequest(BaseModel):
    message: str
    now: datetime | None = None


class AgentReservePreviewRequest(AliasCompatibleModel):
    message: str
    now: datetime | None = None
    auto_confirm: bool = Field(default=False, alias="autoConfirm")


class AgentReserveConfirmRequest(AliasCompatibleModel):
    seat_id: int = Field(alias="seatId")
    reservation_date: date = Field(alias="date")
    start_time: time = Field(alias="startTime")
    end_time: time = Field(alias="endTime")
