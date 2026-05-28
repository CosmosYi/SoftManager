# 数据库设计

**版本**: 1.0.0  
**日期**: 2026-04-21

---

## 目录

1. [设计目标](#1-设计目标)
2. [存储架构](#2-存储架构)
3. [核心实体关系](#3-核心实体关系)
4. [表结构说明](#4-表结构说明)
5. [约束与索引策略](#5-约束与索引策略)
6. [迁移策略](#6-迁移策略)
7. [性能与一致性设计](#7-性能与一致性设计)
8. [环境与文件说明](#8-环境与文件说明)

---

## 1. 设计目标

数据库设计围绕以下目标展开：

- **预约冲突可控**: 同一座位同一时间段不能被重复预约。
- **业务历史可追溯**: 预约、签到、违约、通知、审计日志都需要留痕。
- **权限模型可配置**: 角色与权限关系可通过数据维护。
- **环境切换简单**: 开发环境可用 SQLite，生产环境切换 MySQL。
- **便于演示与扩展**: 既支持课程展示，又保留后续扩展空间。

---

## 2. 存储架构

### 2.1 主存储

系统当前采用：

- **开发环境**: SQLite
- **生产环境**: MySQL 8.0+
- **ORM/迁移**: SQLAlchemy 2.0 + Alembic

其中 Redis 只承担缓存和分布式锁角色，不保存核心业务主数据。

### 2.2 业务表划分

按当前 `backend/app/database.py` 与主线 Alembic 迁移，数据库包含 13 张核心业务表：

1. `users`
2. `study_rooms`
3. `seats`
4. `opening_rules`
5. `reservations`
6. `reservation_slots`
7. `room_sign_codes`
8. `violation_records`
9. `notifications`
10. `audit_logs`
11. `sessions`
12. `role_permissions`
13. `system_parameters`

若使用 Alembic 管理数据库，还会额外存在迁移版本表 `alembic_version`。

---

## 3. 核心实体关系

### 3.1 关系概览

```text
users
 ├── reservations.student_id
 ├── notifications.receiver_id
 ├── violation_records.student_id
 ├── audit_logs.actor_id
 └── sessions.user_id

study_rooms
 ├── seats.room_id
 ├── opening_rules.room_id
 ├── reservations.room_id
 └── room_sign_codes.room_id

seats
 ├── reservations.seat_id
 └── reservation_slots.seat_id

reservations
 ├── reservation_slots.reservation_id
 ├── violation_records.reservation_id
 └── notifications.reservation_id
```

### 3.2 建模思路

- **自习室与座位分离**: 一个自习室可管理多个座位。
- **预约主表与时间段表分离**: `reservations` 记录业务事实，`reservation_slots` 用于冲突检测。
- **行为留痕分表**: 通知、违约、审计独立存储，便于追溯和统计。
- **权限轻量化**: 当前采用 `role_permissions` 保存角色到权限的映射，用户角色保存在 `users.roles`。

---

## 4. 表结构说明

以下字段说明以当前 SQLAlchemy 模型为准。

### 4.1 用户与权限

#### `users`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 用户主键 |
| `username` | String(64) | 登录名，唯一 |
| `password` | String(255) | 密码哈希 |
| `department_id` | Integer | 所属院系 ID |
| `roles` | String(255) | 角色集合，逗号分隔 |
| `real_name` | String(64) | 真实姓名 |
| `user_type` | String(32) | 用户类型，如 `STUDENT` |
| `status` | String(32) | 启停状态 |
| `credit_score` | Integer | 信用分，默认 100 |

#### `role_permissions`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `role` | String(64) | 角色名 |
| `permission` | String(128) | 权限标识 |

#### `sessions`

| 字段 | 类型 | 说明 |
|------|------|------|
| `token` | String(64) | 会话主键 |
| `user_id` | Integer | 用户 ID |
| `created_at` | DateTime | 创建时间 |
| `expires_at` | DateTime | 过期时间 |

### 4.2 自习室资源

#### `study_rooms`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 自习室主键 |
| `name` | String(128) | 自习室名称 |
| `campus` | String(64) | 校区 |
| `building` | String(64) | 楼栋 |
| `room_no` | String(64) | 房间号 |
| `open_scope` | String(32) | 开放范围，如 `ALL` / `DEPARTMENT` |
| `owner_department_id` | Integer, nullable | 所属院系 |
| `status` | String(32) | 启停状态 |

#### `seats`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 座位主键 |
| `room_id` | Integer | 所属自习室 |
| `seat_no` | String(64) | 座位编号 |
| `near_power` | Boolean | 是否靠插座 |
| `near_window` | Boolean | 是否靠窗 |
| `status` | String(32) | 启停状态 |

#### `opening_rules`

| 字段 | 类型 | 说明 |
|------|------|------|
| `room_id` | Integer | 自习室 ID，同时为主键 |
| `open_start` | Time | 开放开始时间 |
| `open_end` | Time | 开放结束时间 |
| `status` | String(32) | 规则状态 |

#### `room_sign_codes`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `room_id` | Integer | 自习室 ID |
| `sign_date` | Date | 日期 |
| `code` | String(16) | 当日签到码 |

### 4.3 预约与履约

#### `reservations`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 预约主键 |
| `student_id` | Integer | 预约学生 |
| `seat_id` | Integer | 预约座位 |
| `room_id` | Integer | 所属自习室 |
| `start_at` | DateTime | 开始时间 |
| `end_at` | DateTime | 结束时间 |
| `status` | String(32) | 预约状态 |

状态通常包括：

- `PENDING_SIGN_IN`
- `SIGNED_IN`
- `COMPLETED`
- `CANCELLED_BY_STUDENT`
- `CANCELLED_BY_SYSTEM`

#### `reservation_slots`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `reservation_id` | Integer | 对应预约 |
| `seat_id` | Integer | 对应座位 |
| `slot_start` | DateTime | 时间片开始 |
| `slot_end` | DateTime | 时间片结束 |

该表是预约冲突控制的关键表。

#### `violation_records`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `student_id` | Integer | 学生 ID |
| `reservation_id` | Integer | 对应预约 |
| `violation_type` | String(32) | 违约类型 |
| `occurred_at` | DateTime | 发生时间 |
| `description` | String(255) | 描述 |

### 4.4 通知、审计与参数

#### `notifications`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `receiver_id` | Integer | 接收人 |
| `reservation_id` | Integer | 对应预约 |
| `type` | String(32) | 通知类型 |
| `title` | String(128) | 标题 |
| `content` | String(255) | 内容 |
| `status` | String(32) | 发送/阅读状态 |
| `created_at` | DateTime | 创建时间 |

#### `audit_logs`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer | 主键 |
| `actor_id` | Integer | 操作人 |
| `action` | String(64) | 动作类型 |
| `target_type` | String(64) | 目标类型 |
| `target_id` | Integer | 目标 ID |
| `detail` | String(255) | 详情 |
| `created_at` | DateTime | 操作时间 |

#### `system_parameters`

| 字段 | 类型 | 说明 |
|------|------|------|
| `key` | String(128) | 参数键，主键 |
| `value` | String(255) | 参数值 |

---

## 5. 约束与索引策略

### 5.1 主键与外键

系统通过外键保证主要关系完整性：

- `seats.room_id -> study_rooms.id`
- `opening_rules.room_id -> study_rooms.id`
- `reservations.student_id -> users.id`
- `reservations.seat_id -> seats.id`
- `reservations.room_id -> study_rooms.id`
- `reservation_slots.reservation_id -> reservations.id`
- `reservation_slots.seat_id -> seats.id`
- `notifications.receiver_id -> users.id`
- `notifications.reservation_id -> reservations.id`
- `audit_logs.actor_id -> users.id`

### 5.2 唯一约束

当前代码中明确的唯一性约束包括：

- `users.username` 唯一
- `reservation_slots(seat_id, slot_start)` 唯一

第二条约束保证同一座位在同一时间片不会重复写入，是预约冲突控制的底线。

### 5.3 索引策略

`20260415_000002_add_indexes.py` 中定义了主要性能索引：

- `reservations.student_id`
- `reservations.seat_id`
- `reservations.status`
- `reservations.start_at`
- `reservations(student_id, status)`
- `seats.room_id`
- `seats.status`
- `seats(room_id, status)`
- `reservation_slots.seat_id`
- `reservation_slots.slot_start`
- `violation_records.student_id`
- `violation_records.occurred_at`
- `notifications.receiver_id`
- `notifications.type`
- `notifications.created_at`
- `sessions.user_id`
- `sessions.expires_at`
- `role_permissions.role`

这些索引主要服务于：

- 学生查询自己的预约
- 按座位和时间检测预约冲突
- 管理端按状态、时间筛选记录
- 定时任务扫描待提醒和待取消预约

---

## 6. 迁移策略

数据库演进使用 Alembic 管理，当前主线迁移包括：

1. `20260414_000001_initial_schema.py`
   - 创建初始业务表结构
2. `20260415_000002_add_indexes.py`
   - 增加核心查询索引
3. `20260419_000003_add_credit_score.py`
   - 为 `users` 表增加 `credit_score`

迁移执行方式：

```bash
cd backend
python3 -m alembic upgrade head
```

该策略保证：

- SQLite 与 MySQL 使用统一模型
- 结构变更可重复执行
- 文档、模型、数据库演进路径保持一致

---

## 7. 性能与一致性设计

### 7.1 冲突控制

预约冲突不是只靠 `reservations` 主表判断，而是通过 `reservation_slots` 做更细粒度控制：

- 创建预约时写入时间片记录
- 若同一 `seat_id + slot_start` 已存在，则拒绝重复预约
- 配合服务层锁与事务，降低并发冲突风险

### 7.2 软状态管理

用户、自习室、座位、开放规则都带有 `status` 字段，系统优先采用“改状态”而不是直接删除：

- 有利于保留历史预约关联
- 降低误删基础资源带来的级联影响
- 便于审计和恢复

### 7.3 审计与可追踪性

系统通过以下表形成业务闭环：

- `reservations`: 记录预约事实
- `room_sign_codes`: 记录签到凭证
- `violation_records`: 记录履约失败
- `notifications`: 记录提醒触达
- `audit_logs`: 记录管理动作

因此即使后续扩展统计分析，也不需要重构主数据模型。

---

## 8. 环境与文件说明

### 8.1 根目录中的数据库文件

根目录当前可以看到几类与 `seat` 相关的文件：

- `seat_reservation.db`
- `seat_reservation_dev.db`
- `file:seat-reservation-*`

其中：

- 前两个是项目显式使用的 SQLite 数据库文件
- `file:seat-reservation-*` 也是 SQLite 数据库文件，通常是历史拷贝、调试副本或工具生成的文件，不是源码文档
- 根目录里**没有**单独名为 `seat` 的普通文件或目录

### 8.2 环境切换建议

- 本地开发优先使用 SQLite，启动成本低
- 生产部署使用 MySQL，并通过 `DATABASE_URL` 切换
- 数据结构以 SQLAlchemy 模型和 Alembic 迁移为准，不应手工维护多份分叉 schema

---

**上一篇**: [前端架构详解](03-frontend-architecture.md)
