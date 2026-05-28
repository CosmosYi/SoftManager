# 后端架构详解

**版本**: 1.0.0  
**日期**: 2026-04-19

---

## 目录

1. [技术栈](#1-技术栈)
2. [目录结构](#2-目录结构)
3. [分层架构](#3-分层架构)
4. [核心模块](#4-核心模块)
5. [设计模式](#5-设计模式)
6. [数据流转](#6-数据流转)

---

## 1. 技术栈

### 1.1 核心框架

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.11+ | 编程语言 |
| FastAPI | 0.115+ | Web 框架 |
| SQLAlchemy | 2.0+ | ORM 框架 |
| Alembic | 1.14+ | 数据库迁移 |
| Pydantic | 2.10+ | 数据验证 |
| APScheduler | 3.10+ | 定时任务 |
| Redis | 5.2+ | 缓存和分布式锁 |
| pytest | 8.3+ | 测试框架 |
| Loguru | - | 日志框架 |

### 1.2 为什么选择这些技术？

**FastAPI**:
- 高性能（基于 Starlette 和 Pydantic）
- 自动生成 OpenAPI 文档
- 类型提示支持
- 异步支持
- 开发效率高

**SQLAlchemy 2.0**:
- 成熟稳定的 ORM
- 支持多种数据库
- 强大的查询能力
- 类型提示支持（2.0 新特性）

**Pydantic**:
- 自动数据验证
- 类型安全
- JSON 序列化/反序列化
- 与 FastAPI 深度集成

**APScheduler**:
- 灵活的任务调度
- 支持多种触发器
- 持久化支持
- 易于集成

---

## 2. 目录结构

```text
backend/
├── app/
│   ├── core/                          # 应用核心与装配
│   │   ├── app_factory.py            # FastAPI 应用工厂
│   │   ├── config.py                 # 配置加载
│   │   ├── container.py              # 依赖注入容器
│   │   └── clock.py                  # 时间抽象
│   ├── api/                           # HTTP 接口层
│   │   ├── dependencies.py           # 认证与权限依赖
│   │   ├── error_handlers.py         # 全局异常处理
│   │   ├── route_context.py          # 路由共享上下文
│   │   ├── schemas.py                # API DTO / Pydantic 模型
│   │   ├── pagination.py             # 分页模型
│   │   ├── middleware/
│   │   │   └── rate_limit.py         # 限流中间件
│   │   └── routes/
│   │       ├── __init__.py           # 路由注册入口
│   │       ├── auth.py               # 认证接口分组
│   │       ├── reservation.py        # 预约接口分组
│   │       ├── admin.py              # 管理接口分组
│   │       ├── assistant.py          # 智能助手接口分组
│   │       └── system.py             # 系统接口分组
│   ├── domain/                        # 领域对象
│   │   ├── constants.py              # 领域常量
│   │   └── models.py                 # 领域模型
│   ├── modules/                       # 业务模块
│   │   ├── auth/service.py           # 认证服务
│   │   ├── reservation/service.py    # 预约服务
│   │   ├── admin/service.py          # 管理服务
│   │   ├── assistant/
│   │   │   ├── service.py            # 智能助手/Agent 服务
│   │   │   └── intent_provider.py    # LLM 意图解析
│   │   ├── signin/service.py         # 签到服务
│   │   ├── notification/service.py   # 通知服务
│   │   ├── audit/service.py          # 审计服务
│   │   └── rbac/service.py           # RBAC 服务
│   ├── infrastructure/                # 技术实现细节
│   │   ├── persistence/
│   │   │   ├── repository.py         # 持久化抽象出口
│   │   │   ├── inmemory.py           # 内存仓储实现
│   │   │   ├── sqlalchemy_repository.py # SQLAlchemy 实现
│   │   │   └── seed.py               # 初始化数据
│   │   ├── cache/client.py           # Redis 缓存客户端
│   │   ├── lock/distributed.py       # 分布式锁
│   │   ├── monitoring/metrics.py     # Prometheus 指标
│   │   ├── scheduler/scheduler.py    # 定时任务
│   │   └── security/jwt.py           # 密码和 JWT
│   ├── core/logging.py               # 日志配置
│   └── main.py                        # 应用入口
├── tests/                             # 测试代码
├── alembic/                           # 数据库迁移
├── requirements.txt                   # Python 依赖
└── pytest.ini                         # pytest 配置
```

---

## 3. 分层架构

系统采用“核心装配 + 接口层 + 业务模块 + 基础设施”的混合式分层架构：

```
┌─────────────────────────────────────────────────────────────┐
│                      API 接口层 (API)                         │
│  职责：请求路由、参数验证、响应序列化、异常映射                │
│  目录：app/api                                                 │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────┐
│                   业务模块层 (Modules)                        │
│  职责：按业务域组织服务、策略和流程编排                        │
│  模块：auth / reservation / admin / assistant 等             │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    领域模型层 (Domain)                        │
│  职责：领域实体、业务规则、值对象                              │
│  模块：User, StudyRoom, Seat, Reservation 等                 │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                  基础设施层 (Infrastructure)                   │
│  职责：持久化、缓存、监控、锁、调度、安全实现                  │
│  模块：persistence / cache / lock / scheduler / security     │
└─────────────────────────────────────────────────────────────┘
```

### 3.1 各层职责

**核心层（core）**:
- 负责应用初始化和依赖装配
- 不承载具体业务规则
- 为 API 层和模块层提供运行时上下文

**API 接口层**:
- 接收 HTTP 请求
- 参数验证（Pydantic）
- 调用业务模块服务
- 序列化响应
- 异常处理

**业务模块层**:
- 按业务域拆分服务，避免所有逻辑堆在 `services.py`
- 编排领域对象与基础设施
- 对外暴露清晰的模块边界

**领域模型层**:
- 定义领域实体
- 封装业务规则
- 不依赖外部框架
- 使用不可变对象

**基础设施层**:
- 抽象并实现数据访问
- 提供缓存、监控、分布式锁、调度、安全等技术能力
- 隔离 MySQL / SQLite / Redis 等外部依赖

---

## 4. 核心模块

### 4.1 配置管理 (config.py)

**职责**: 统一管理应用配置，支持多环境。

**配置加载顺序**:
1. 读取 `.env` 基础配置
2. 读取 `.env.{APP_ENV}` 环境特定配置
3. 环境变量覆盖（最高优先级）

**关键配置**:
```python
@dataclass(frozen=True)
class Settings:
    app_env: str = "dev"                    # 应用环境
    repository_mode: str = "sqlalchemy"     # 仓储模式
    database_url: str = "..."               # 数据库连接
    enable_scheduler: bool = True           # 是否启用定时任务
    session_ttl_minutes: int = 1440         # 会话过期时间
    jwt_secret: str = "..."                 # JWT 密钥
    redis_url: str | None = None            # Redis 连接
```

**生产环境安全检查**:
```python
if settings.app_env == "prod":
    if settings.jwt_secret == "dev-jwt-secret-change-me":
        raise ValueError("生产环境必须设置 JWT_SECRET")
    if "sqlite" in settings.database_url.lower():
        raise ValueError("生产环境不建议使用 SQLite")
```

### 4.2 依赖注入容器 (container.py)

**职责**: 管理所有服务实例，实现依赖注入。

**服务清单**:
- `repo`: 数据仓储
- `cache`: Redis 缓存
- `reservation_service`: 预约服务
- `auth_service`: 认证服务
- `admin_service`: 管理服务
- `sign_service`: 签到服务
- `notification_service`: 通知服务
- `audit_log_service`: 审计日志服务
- `rbac_service`: 权限服务
- `assistant_service`: 智能助手服务
- `agent_service`: Agent 自动预约服务

**构建流程**:
```python
def build_container(...) -> ServiceContainer:
    # 1. 构建仓储
    repo = build_repository(repository_mode, database_url)
    
    # 2. 构建基础设施
    cache = CacheClient(redis_url)
    lock = DistributedLock(cache.client)
    
    # 3. 构建服务（注入依赖）
    return ServiceContainer(
        repo=repo,
        cache=cache,
        reservation_service=ReservationService(repo, lock=lock),
        auth_service=AuthService(repo, cache=cache, ...),
        # ... 其他服务
    )
```

### 4.3 应用工厂 (app_factory.py)

**职责**: 创建和配置 FastAPI 应用实例。

**配置内容**:
1. CORS 中间件
2. 请求日志中间件
3. Prometheus 中间件
4. 超时中间件
5. 限流中间件
6. 异常处理器
7. 定时任务

**中间件执行顺序**:
```
请求 → CORS → 日志 → Prometheus → 超时 → 限流 → 路由 → 响应
```

### 4.4 领域模型 (domain.py)

**设计原则**: 使用不可变数据类，确保一致性。

**核心实体**:

```python
@dataclass(frozen=True)
class User:
    id: int
    username: str
    password: str                    # 哈希后的密码
    department_id: int
    roles: tuple[str, ...] = ("student",)
    real_name: str = ""
    user_type: str = "STUDENT"
    status: str = ENABLED
    credit_score: int = 100

@dataclass(frozen=True)
class StudyRoom:
    id: int
    name: str
    campus: str
    building: str
    room_no: str
    open_scope: str = "ALL"          # ALL/DEPARTMENT
    owner_department_id: int | None = None
    status: str = ENABLED

@dataclass(frozen=True)
class Seat:
    id: int
    room_id: int
    seat_no: str
    near_power: bool = False
    near_window: bool = False
    status: str = ENABLED

@dataclass
class Reservation:
    id: int
    student_id: int
    seat_id: int
    room_id: int
    start_at: datetime
    end_at: datetime
    status: str = "PENDING_SIGN_IN"
```

**状态流转**:
```
PENDING_SIGN_IN → SIGNED_IN → COMPLETED
                ↓
        CANCELLED_BY_STUDENT
                ↓
        CANCELLED_BY_SYSTEM
```

---

## 5. 设计模式

### 5.1 仓储模式 (Repository Pattern)

**目的**: 将数据访问逻辑与业务逻辑分离。

**优势**:
- 便于单元测试
- 便于切换数据源
- 业务逻辑与数据访问解耦

**实现**:
- 定义统一的 Repository 接口
- InMemoryRepository（测试用）
- SQLAlchemyRepository（生产用）

### 5.2 依赖注入 (Dependency Injection)

**目的**: 降低模块间耦合，提高可测试性。

**实现**:
- ServiceContainer 管理所有服务
- 通过构造函数注入依赖
- 应用启动时构建依赖图

### 5.3 策略模式 (Strategy Pattern)

**应用场景**:
- 智能助手：LLM 优先，规则兜底
- 缓存策略：Redis 可用时使用，不可用时降级

### 5.4 工厂模式 (Factory Pattern)

**应用**:
- `create_app()`: 创建 FastAPI 应用
- `build_container()`: 创建服务容器
- `build_repository()`: 创建仓储实例

---

## 6. 数据流转

### 6.1 预约流程

```
用户请求
    ↓
API 路由层（routes.py）
    ├─ 验证 Token
    ├─ 验证参数
    └─ 调用服务
        ↓
业务服务层（ReservationService）
    ├─ 验证业务规则
    ├─ 检查座位可用性
    ├─ 获取分布式锁
    └─ 调用仓储
        ↓
仓储层（Repository）
    ├─ 检查冲突
    ├─ 创建预约记录
    ├─ 创建时间段记录
    └─ 提交事务
        ↓
数据库（MySQL/SQLite）
    └─ 持久化数据
```

### 6.2 认证流程

```
登录请求
    ↓
API 路由层
    └─ 调用 AuthService.login()
        ↓
AuthService
    ├─ 验证用户名密码
    ├─ 创建会话记录
    ├─ 生成 JWT Token
    └─ 返回 Token 和用户信息
        ↓
客户端
    └─ 存储 Token，后续请求携带
```

### 6.3 权限检查流程

```
API 请求
    ↓
require_permission()
    ├─ 解析 Token
    ├─ 获取用户信息
    ├─ 查询用户权限（优先从缓存）
    └─ 检查是否有所需权限
        ├─ 有权限 → 继续处理
        └─ 无权限 → 返回 403
```

---

**下一篇**: [前端架构详解](03-frontend-architecture.md)
