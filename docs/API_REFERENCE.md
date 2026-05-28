# 自习座位预约系统 API

版本：1.0.0


## 自习座位预约系统 API 文档

这是一个完整的自习座位预约管理系统，支持学生预约、签到、管理员管理、RBAC 权限控制等功能。

### 主要功能

- **学生端**：座位搜索、预约、签到、历史记录、智能助手
- **管理端**：自习室管理、座位管理、违约记录、通知管理
- **系统管理**：用户管理、角色权限配置、审计日志、系统参数

### 认证方式

所有需要认证的接口都使用 Bearer Token 认证：

```
Authorization: Bearer <access_token>
```

通过 `/api/auth/login` 接口获取 access token。

### 技术栈

- FastAPI + SQLAlchemy + Alembic
- MySQL / SQLite
- Redis（缓存和分布式锁）
- APScheduler（定时任务）
        

## 接口列表


### 其他

#### `GET` /health

**Health**

---

#### `GET` /api/reservations/current

**Current Reservations**

---

#### `GET` /api/reservations/history

**Reservation History**

---

#### `POST` /api/reservations/{reservation_id}/cancel

**Cancel Reservation**

---

#### `POST` /api/reservations/{reservation_id}/sign-in

**Sign In**

---

#### `GET` /api/admin/rooms

**Admin Rooms**

---

#### `POST` /api/admin/rooms

**Admin Create Room**

---

#### `PUT` /api/admin/rooms/{room_id}

**Admin Update Room**

---

#### `POST` /api/admin/rooms/{room_id}/status

**Admin Update Room Status**

---

#### `GET` /api/admin/seats

**Admin Seats**

---

#### `POST` /api/admin/seats

**Admin Create Seat**

---

#### `GET` /api/admin/opening-rules

**Admin Opening Rules**

---

#### `PUT` /api/admin/opening-rules/{room_id}

**Admin Update Opening Rule**

---

#### `PUT` /api/admin/seats/{seat_id}

**Admin Update Seat**

---

#### `POST` /api/admin/seats/{seat_id}/status

**Admin Update Seat Status**

---

#### `GET` /api/admin/parameters

**Admin Parameters**

---

#### `PUT` /api/admin/parameters/{key}

**Admin Update Parameter**

---

#### `POST` /api/admin/sign-codes

**Admin Generate Sign Code**

---

#### `POST` /api/admin/tasks/auto-cancel

**Admin Auto Cancel**

---

#### `GET` /api/admin/violations

**Admin Violations**

---

#### `GET` /api/notifications

**Notifications**

---

#### `GET` /api/admin/notifications

**Admin Notifications**

---

#### `POST` /api/admin/tasks/reminders

**Admin Generate Reminders**

---

#### `GET` /api/admin/rbac/roles

**Admin Rbac Roles**

---

#### `PUT` /api/admin/rbac/roles/{role}/permissions

**Admin Update Role Permissions**

---

#### `PUT` /api/admin/rbac/users/{user_id}/roles

**Admin Update User Roles**

---

#### `GET` /api/admin/users

**Admin Users**

---

#### `POST` /api/admin/users

**Admin Create User**

---

#### `PUT` /api/admin/users/{user_id}

**Admin Update User**

---

#### `GET` /api/admin/audit-logs

**Admin Audit Logs**

---

#### `GET` /api/stats/dashboard

**Stats Dashboard**

统计数据接口 - 返回仪表盘所需的所有统计数据

---

#### `POST` /api/assistant/chat

**Assistant Chat**

---

#### `POST` /api/assistant/agent-reserve

**Assistant Agent Reserve**

---

#### `POST` /api/assistant/agent-reserve/confirm

**Assistant Agent Reserve Confirm**

---


### 座位

#### `GET` /api/seats/search

**搜索可用座位**

根据时间段和座位属性搜索可预约的座位

---


### 认证

#### `POST` /api/auth/login

**用户登录**

使用用户名和密码登录，返回 access token 和用户信息

---

#### `GET` /api/auth/me

**获取当前用户信息**

根据 Authorization header 中的 token 获取当前登录用户的详细信息

---


### 预约

#### `POST` /api/reservations

**创建预约**

学生创建座位预约

---


## 数据模型

### AgentReserveConfirmRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| seatId | integer |  |
| date | string |  |
| startTime | string |  |
| endTime | string |  |

### AgentReservePreviewRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| message | string |  |
| now | string |  |
| autoConfirm | boolean |  |

### ApiResponse

| 字段 | 类型 | 说明 |
|------|------|------|
| code | integer |  |
| message | string |  |
| data | object |  |

### AssistantChatRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| message | string |  |
| now | string |  |

### AutoCancelRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| now | string |  |

### CreateReservationRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| studentId | object |  |
| seatId | integer |  |
| date | string |  |
| startTime | string |  |
| endTime | string |  |

### CreateRoomRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| name | string |  |
| campus | string |  |
| building | string |  |
| roomNo | string |  |
| openScope | string |  |
| ownerDepartmentId | object |  |
| status | string |  |
| openStart | object |  |
| openEnd | object |  |

### CreateSeatRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| roomId | integer |  |
| seatNo | string |  |
| nearPower | boolean |  |
| nearWindow | boolean |  |
| status | string |  |

### CreateUserRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string |  |
| password | string |  |
| departmentId | integer |  |
| roles | array |  |
| realName | string |  |
| userType | string |  |
| status | string |  |

### GenerateSignCodeRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| roomId | integer |  |
| date | string |  |

### HTTPValidationError

| 字段 | 类型 | 说明 |
|------|------|------|
| detail | array |  |

### LoginRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string |  |
| password | string |  |

### SignInRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| code | string |  |
| now | string |  |

### UpdateOpeningRuleRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| openStart | string |  |
| openEnd | string |  |
| status | string |  |

### UpdateParameterRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| value | string |  |

### UpdateRolePermissionsRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| permissions | array |  |

### UpdateStatusRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string |  |

### UpdateUserRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| departmentId | integer |  |
| status | string |  |
| realName | string |  |

### UpdateUserRolesRequest

| 字段 | 类型 | 说明 |
|------|------|------|
| roles | array |  |

### ValidationError

| 字段 | 类型 | 说明 |
|------|------|------|
| loc | array |  |
| msg | string |  |
| type | string |  |
| input | object |  |
| ctx | object |  |

