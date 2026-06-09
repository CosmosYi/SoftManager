# 当前代码架构说明

> 适用时间：2026-06-09  
> 项目：自习座位预约系统  
> 课程关注点：代码风格、组织管理、结构设计、模块划分、可维护性

## 1. 项目总体说明

本项目是一个自习座位预约管理系统，包含学生端、管理端、系统管理、签到、通知、违约记录、审计日志、RBAC 权限控制、智能助手和 Agent 自动预约等功能。

当前代码采用“前后端分离 + 后端分层架构”的组织方式：

```text
用户浏览器
  |
  | HTTP / REST API
  v
Vue 3 前端
  |
  | 调用 /api/*
  v
FastAPI 后端
  |
  | 服务层依赖领域协议
  v
领域模型与仓储协议
  |
  | 运行时由容器装配
  v
SQLAlchemy / SQLite / MySQL
```

正常启动时，后端默认使用 SQLAlchemy 数据库仓储，默认数据库地址是：

```text
sqlite:///./seat_reservation.db
```

只有显式设置下面环境变量时，才会使用内存仓库：

```bash
SEAT_REPOSITORY=memory
```

## 2. 顶层目录结构

```text
SoftManager/
├── backend/                 # FastAPI 后端
│   ├── app/                 # 后端应用代码
│   ├── tests/               # 后端单元、集成、安全、架构测试
│   ├── alembic/             # 数据库迁移
│   └── README.md            # 后端说明
├── frontend/                # Vue 3 前端
│   ├── src/                 # 前端源码
│   ├── package.json         # 前端依赖与脚本
│   └── README.md            # 前端说明
├── docs/                    # 项目文档
├── scripts/                 # 开发、部署、检查脚本
└── README.md                # 项目总说明
```

## 3. 后端架构

后端是当前项目里最核心的部分，采用分层结构：

```text
backend/app/
├── api/                     # 接口层：HTTP 入参、出参、路由注册、异常处理
├── core/                    # 应用核心：配置、容器、日志、缓存键、业务指标常量
├── domain/                  # 领域层：领域模型、常量、仓储协议
├── modules/                 # 业务服务层：认证、预约、管理、签到、通知、审计等
└── infrastructure/          # 基础设施层：数据库、缓存、锁、JWT、调度器、监控
```

### 3.1 启动入口

后端入口是：

```text
backend/app/main.py
```

该文件只创建应用：

```python
app = create_app()
```

实际启动逻辑在：

```text
backend/app/core/app_factory.py
```

`create_app()` 主要负责：

1. 加载配置。
2. 配置日志。
3. 构建服务容器。
4. 创建定时任务。
5. 注册中间件。
6. 注册异常处理器。
7. 注册 `/health`、`/metrics`、`/demo`。
8. 注册所有业务 API 路由。

### 3.2 配置加载

配置文件：

```text
backend/app/core/config.py
```

配置加载优先级：

1. `.env`
2. `.env.{APP_ENV}`
3. 真实环境变量

关键配置项：

```text
SEAT_REPOSITORY=sqlalchemy
DATABASE_URL=sqlite:///./seat_reservation.db
ENABLE_SCHEDULER=1
AUTO_SEED_DEMO_DATA=0
JWT_SECRET=dev-jwt-secret-change-me
REDIS_URL=
```

当前默认值中：

- `SEAT_REPOSITORY` 默认是 `sqlalchemy`
- `DATABASE_URL` 默认是 SQLite 文件数据库
- `ENABLE_SCHEDULER` 默认开启
- `AUTO_SEED_DEMO_DATA` 默认关闭

### 3.3 容器装配

容器文件：

```text
backend/app/core/container.py
```

它负责把基础设施实现装配给业务服务。核心逻辑是：

```text
repository_mode == "sqlalchemy"
  -> create_sqlalchemy_repository(database_url)

repository_mode != "sqlalchemy"
  -> InMemoryRepository()
```

容器最终会创建这些业务服务：

```text
AuthService
ReservationService
AdminService
SignInService
NotificationService
AuditLogService
RbacService
AssistantService
AgentReservationService
SystemService
```

这样做的好处是：服务层不关心底层到底是 SQLite、MySQL，还是内存实现，只依赖领域层定义的仓储协议。

## 4. 后端 API 层

API 层目录：

```text
backend/app/api/
├── routes/                  # 路由模块
├── schemas.py               # Pydantic 请求/响应模型
├── route_context.py         # 路由共享上下文
├── presenters.py            # 响应对象组装
├── error_handlers.py        # 统一异常处理
└── middleware/              # API 中间件
```

### 4.1 路由组织

路由注册入口：

```text
backend/app/api/routes/__init__.py
```

当前路由按业务模块拆分：

```text
backend/app/api/routes/
├── auth.py                  # 登录、当前用户
├── reservation.py           # 座位搜索、预约、取消、签到、通知
├── system.py                # 系统仪表盘统计
├── assistant.py             # 智能助手、Agent 自动预约
├── admin.py                 # 管理端路由聚合入口
├── admin_rooms.py           # 自习室、开放规则
├── admin_seats.py           # 座位管理
├── admin_reservations.py    # 签到码、自动取消、违约、通知任务
├── admin_system.py          # 系统参数、审计日志
└── admin_rbac.py            # RBAC、用户管理
```

`admin.py` 现在只做聚合注册，不直接写具体接口逻辑。这一点对代码组织很重要，避免管理端所有接口堆在一个大文件里。

### 4.2 RouteContext

文件：

```text
backend/app/api/route_context.py
```

`RouteContext` 是路由层共享上下文，里面包含：

- 当前用户解析。
- Bearer token 解析。
- 权限校验。
- 审计日志记录。
- 响应对象转换方法。
- 各业务服务引用。

路由层通过它调用服务，而不是自己到处创建服务对象。

### 4.3 Presenters

文件：

```text
backend/app/api/presenters.py
```

它负责把领域对象转成 API 返回结构，例如：

- `Reservation` -> `ReservationItem`
- `Seat` -> `SeatSearchItem`
- `StudyRoom` -> `RoomItem`
- `NotificationRecord` -> `NotificationItem`
- `AuditLogRecord` -> `AuditLogItem`

这样可以避免路由函数里反复写字段拼装代码。

## 5. 领域层

领域层目录：

```text
backend/app/domain/
├── models.py                # 领域数据模型
├── constants.py             # 领域常量
└── ports.py                 # 仓储协议
```

### 5.1 领域模型

主要领域模型包括：

```text
User
StudyRoom
Seat
OpeningRule
Reservation
ReservationSlot
RoomSignCode
ViolationRecord
NotificationRecord
AuditLogRecord
SessionRecord
```

这些模型描述业务概念，不直接绑定 SQLAlchemy ORM。

### 5.2 仓储协议

文件：

```text
backend/app/domain/ports.py
```

它定义了按业务场景拆分的协议：

```text
AuthRepository
ReservationRepository
AdminRepository
SignInRepository
NotificationRepository
AuditRepository
RbacRepository
AssistantRepository
DashboardStatsRepository
PresenterRepository
```

服务层依赖这些协议，而不是直接依赖 `SQLAlchemyRepository`。这是一种依赖倒置设计：业务服务面向抽象，基础设施提供实现。

## 6. 业务服务层

业务服务目录：

```text
backend/app/modules/
├── auth/service.py          # 登录、JWT、当前用户、权限读取
├── reservation/service.py   # 座位搜索、预约创建、取消、历史记录
├── admin/service.py         # 自习室、座位、开放规则、系统参数管理
├── signin/service.py        # 签到码、签到、自动取消、违约
├── notification/service.py  # 预约提醒、迟到提醒、通知查询
├── audit/service.py         # 审计日志
├── rbac/service.py          # 角色权限、用户角色、用户管理
├── system/service.py        # 仪表盘统计
└── assistant/               # 智能助手和 Agent 自动预约
```

服务层是业务规则的主要位置。比如：

- 预约服务负责检查时间是否合法、座位是否可用、是否冲突。
- 签到服务负责校验签到码、处理未签到自动取消、生成违约记录。
- RBAC 服务负责角色权限和用户管理。
- Admin 服务负责管理端房间、座位、开放规则和系统参数。

当前已经通过架构测试约束：`app/modules` 不允许直接导入 `app.infrastructure`。这能防止业务逻辑和数据库实现耦合。

## 7. 基础设施层

基础设施目录：

```text
backend/app/infrastructure/
├── persistence/             # 持久化实现
├── cache/client.py          # Redis 缓存客户端
├── lock/distributed.py      # 分布式锁
├── monitoring/metrics.py    # Prometheus 指标
├── scheduler/scheduler.py   # APScheduler 定时任务
└── security/jwt.py          # JWT、密码哈希
```

### 7.1 持久化层

持久化目录：

```text
backend/app/infrastructure/persistence/
├── inmemory.py              # 内存仓库，主要用于测试或快速演示
├── seed.py                  # 演示数据初始化
├── sqlalchemy_repository.py # SQLAlchemy 仓储组合入口
├── sqlalchemy_auth.py       # 用户、认证、RBAC、用户管理
├── sqlalchemy_rooms.py      # 自习室、座位、开放规则
├── sqlalchemy_reservations.py # 预约、签到码、违约记录
├── sqlalchemy_records.py    # 通知、审计日志、系统参数
├── sqlalchemy_models.py     # SQLAlchemy ORM 模型
└── sqlalchemy_mappers.py    # ORM 模型和领域模型互转
```

当前 SQLAlchemy 仓储已经拆成多个 Operations 类。`sqlalchemy_repository.py` 只负责：

1. 处理数据库连接参数。
2. 创建 SQLAlchemy engine。
3. 初始化表结构。
4. 提供 `_session()`。
5. 组合各个持久化操作类。

具体业务读写方法分散在对应职责文件中，避免一个仓储文件承载所有领域操作。

### 7.2 数据库模式

正常运行默认使用：

```text
SEAT_REPOSITORY=sqlalchemy
DATABASE_URL=sqlite:///./seat_reservation.db
```

可以切换到 MySQL：

```bash
SEAT_REPOSITORY=sqlalchemy
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/seat_reservation
```

迁移工具使用 Alembic：

```bash
cd backend
python3 -m alembic upgrade head
```

### 7.3 定时任务

定时任务在：

```text
backend/app/infrastructure/scheduler/scheduler.py
```

当前主要任务：

1. 生成预约前提醒。
2. 生成迟到提醒。
3. 自动取消超时未签到预约。
4. 生成违约记录。

## 8. 前端架构

前端技术栈：

```text
Vue 3
TypeScript
Vite
Vue Router
Pinia
Element Plus
ECharts
Vitest
```

前端目录：

```text
frontend/src/
├── app/                     # 应用入口、根组件、路由、导航、布局
├── modules/                 # 业务模块
├── shared/                  # 共享 API、组件、组合函数、类型、工具
└── features/                # 可单测的纯业务逻辑
```

### 8.1 app 层

```text
frontend/src/app/
├── main.ts
├── App.vue
├── router/index.ts
├── navigation/index.ts
└── layout/
```

`app/router/index.ts` 定义页面路由和角色校验：

- 学生页面要求 `student`
- 管理页面要求 `admin` 或 `sysadmin`
- 系统参数、RBAC、用户管理要求 `sysadmin`

### 8.2 modules 层

```text
frontend/src/modules/
├── auth/
├── student/
├── admin/
└── assistant/
```

每个模块内部放自己的 API、页面、组件和状态逻辑。例如：

```text
modules/admin/
├── api.ts
└── pages/
    ├── AdminRoomsPage.vue
    ├── AdminSeatsPage.vue
    ├── AdminOpeningRulesPage.vue
    ├── AdminParametersPage.vue
    ├── AdminRbacPage.vue
    └── AdminUsersPage.vue
```

### 8.3 shared 层

```text
frontend/src/shared/
├── api/http.ts
├── api/system.ts
├── components/
├── composables/
├── types/
└── utils/
```

`shared` 只放跨模块复用的内容，不能反向依赖 `app` 或 `modules`。

### 8.4 旧兼容层清理

旧的 `api/`、`components/`、`views/`、`stores/`、`types/` 兼容目录已经删除。当前前端只保留 `app/`、`modules/`、`shared/`、`features/` 四个主要源码层次。

## 9. 典型业务流程

### 9.1 用户登录

```text
LoginPage.vue
  -> modules/auth/api.ts
  -> POST /api/auth/login
  -> api/routes/auth.py
  -> AuthService.login()
  -> AuthRepository.authenticate_user()
  -> SQLAlchemyAuthOperations
  -> 返回 accessToken + user
```

### 9.2 学生预约座位

```text
StudentSeatsPage.vue
  -> modules/student/api.ts
  -> GET /api/seats/search
  -> ReservationService.search_available_seats()
  -> 查询房间、座位、开放规则、冲突预约
  -> 返回可预约座位

StudentSeatsPage.vue
  -> POST /api/reservations
  -> ReservationService.create_reservation()
  -> 创建 Reservation + ReservationSlot
  -> SQLAlchemyReservationOperations.create_reservation()
```

### 9.3 学生签到

```text
StudentSignInPage.vue
  -> POST /api/reservations/{id}/sign-in
  -> SignInService.sign_in()
  -> 校验预约、签到码、时间窗口
  -> 更新预约状态为 SIGNED_IN
```

### 9.4 管理员管理自习室

```text
AdminRoomsPage.vue
  -> modules/admin/api.ts
  -> /api/admin/rooms
  -> admin_rooms.py
  -> AdminService
  -> SQLAlchemyRoomSeatOperations
  -> record_audit()
  -> AuditLogService
```

### 9.5 定时提醒和自动取消

```text
APScheduler
  -> NotificationService.generate_due_notifications()
  -> SignInService.auto_cancel_no_show()
  -> 更新预约状态
  -> 创建违约记录
  -> 创建通知记录
```

## 10. 权限设计

系统使用 RBAC 权限模型。

主要角色：

```text
student
admin
sysadmin
```

典型权限：

```text
room:view
room:manage
seat:view
seat:manage
reservation:view
reservation:operate
violation:view
rbac:manage
system:param
```

后端每个需要权限的接口会通过：

```text
RouteContext.require_permission()
```

校验当前用户是否拥有对应权限。

## 11. 测试与规范守护

后端当前测试状态：

```text
121 passed, 7 skipped
```

前端当前测试状态来自最近一次验证：

```text
13 passed，33 tests passed
```

### 11.1 后端测试重点

```text
backend/tests/
├── test_api.py
├── test_integration.py
├── test_security.py
├── test_permissions.py
├── test_sqlalchemy_repository.py
├── test_concurrent_reservation.py
├── test_architecture.py
└── test_architecture_layout.py
```

其中架构测试会检查：

1. 业务模块不能直接导入基础设施。
2. 管理端路由必须按职责拆分。
3. 演示数据 seed 逻辑不能放回仓储实现。
4. SQLAlchemy 仓储入口只能做组合，不应重新放业务 CRUD 方法。

### 11.2 前端测试重点

```text
frontend/src/architecture.test.ts
```

它会检查：

1. 前端是否按 `app / modules / shared / features` 组织。
2. 模块代码只能依赖 `app`、`modules`、`shared`、`features` 中的正式路径。
3. `shared` 和 `features` 不能反向依赖 `app` 或 `modules`。

这类测试的价值在于：代码结构不是靠口头约定，而是由自动化测试持续约束。

## 12. 运行方式

### 12.1 启动后端

```bash
cd backend
uvicorn app.main:app --reload
```

访问：

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/health
http://127.0.0.1:8000/demo
```

### 12.2 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问：

```text
http://localhost:5173
```

### 12.3 运行测试

后端：

```bash
cd backend
.venv/bin/python -m pytest -q
```

前端：

```bash
cd frontend
npm test
```

前端构建：

```bash
cd frontend
npm run build
```

## 13. 当前架构优点

1. 后端分层清晰：API、core、domain、modules、infrastructure 各自职责明确。
2. 服务层依赖领域协议，不直接绑定数据库实现。
3. 管理端 API 已按后台管理子域拆分，避免大路由文件。
4. SQLAlchemy 持久化已按职责拆分，入口文件只做组合。
5. API 返回组装集中在 presenters，路由代码更薄。
6. RBAC、审计日志、通知、定时任务形成完整管理闭环。
7. 测试覆盖功能、权限、安全、并发、持久化和架构约束。
8. 前端也已从旧的平铺结构转为 `app / modules / shared / features`。

## 14. 当前仍可继续改进的点

1. `InMemoryRepository` 仍然偏大，但它主要服务测试和演示，优先级低于 SQLAlchemy。
2. `backend/app/api/schemas.py` 仍是集中式 schema 文件，后续可按 `auth / reservation / admin / assistant` 拆分。
3. 生产环境还需要更完整的配置管理、备份恢复、日志采集和告警策略。
4. 如果项目继续扩大，可以为复杂流程补充更多集成测试和端到端测试。

## 15. 给课程汇报的讲解重点

讲解时可以按下面顺序展开：

1. 项目是前后端分离系统，后端默认使用数据库仓储。
2. 后端采用分层架构：API 层、业务服务层、领域层、基础设施层。
3. 服务层只依赖 `domain/ports.py` 中的协议，实现依赖倒置。
4. 管理端路由按业务子域拆分，避免一个大文件维护所有接口。
5. SQLAlchemy 仓储按职责拆分为多个 Operations 类，入口只做组合。
6. 前端按 `app / modules / shared / features` 组织，模块边界清楚。
7. 架构规范通过自动化测试守护，防止后续代码退化。
