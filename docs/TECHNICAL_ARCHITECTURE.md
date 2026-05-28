# 自习座位预约系统 - 技术架构文档

**版本**: 1.0.0  
**日期**: 2026-04-21  
**作者**: 26-30 组

---

## 📋 目录

1. [系统概述](#1-系统概述)
2. [总体架构设计](#2-总体架构设计)
3. [后端架构详解](#3-后端架构详解)
4. [前端架构详解](#4-前端架构详解)
5. [数据库设计](#5-数据库设计)
6. [核心技术栈](#6-核心技术栈)
7. [关键技术实现](#7-关键技术实现)
8. [部署架构](#8-部署架构)
9. [开发指南](#9-开发指南)
10. [性能优化](#10-性能优化)
11. [安全设计](#11-安全设计)
12. [测试策略](#12-测试策略)

---

## 1. 系统概述

### 1.1 项目背景

自习座位预约系统是一个面向高校的座位管理平台，旨在解决图书馆、自习室等公共学习空间的座位分配问题。系统支持学生在线预约、签到、管理员管理、智能推荐等功能。

### 1.2 核心目标

- **高可用性**: 支持高并发预约场景，确保系统稳定性
- **易用性**: 提供简洁直观的用户界面
- **可扩展性**: 模块化设计，便于功能扩展
- **智能化**: 集成 AI 助手，提供智能推荐和自动预约
- **安全性**: 完善的权限控制和数据安全保障

### 1.3 技术选型原则

- **成熟稳定**: 选择经过生产验证的技术栈
- **开发效率**: 优先考虑开发效率和维护成本
- **性能优先**: 关键路径优化，确保响应速度
- **社区活跃**: 选择社区活跃、文档完善的技术

### 1.4 项目统计

- **代码行数**: ~23,000 行
- **源文件数**: ~4,952 个
- **测试用例**: 105 个（93 后端 + 12 前端）
- **测试覆盖率**: > 70%
- **API 接口数**: 50+ 个
- **数据表数**: 13 个核心业务表（如含 `alembic_version` 则为 14 个）

---

## 2. 总体架构设计

### 2.1 架构风格

系统采用**前后端分离**的架构风格，遵循**领域驱动设计（DDD）**和**分层架构**原则。

```
┌─────────────────────────────────────────────────────────────────┐
│                        客户端层 (Client)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   浏览器      │  │   移动端      │  │   桌面端      │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              ↓ HTTPS/REST API
┌─────────────────────────────────────────────────────────────────┐
│                      前端应用层 (Frontend)                        │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Vue 3 SPA (Single Page Application)                     │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐        │   │
│  │  │ 视图层      │  │ 状态管理    │  │ 路由控制    │        │   │
│  │  │ (Views)    │  │ (Pinia)    │  │ (Router)   │        │   │
│  │  └────────────┘  └────────────┘  └────────────┘        │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐        │   │
│  │  │ API 客户端  │  │ 组件库      │  │ 工具函数    │        │   │
│  │  └────────────┘  └────────────┘  └────────────┘        │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓ HTTP/JSON
┌─────────────────────────────────────────────────────────────────┐
│                      后端应用层 (Backend)                         │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  FastAPI Application                                     │   │
│  │  ┌────────────────────────────────────────────┐ │   │
│  │  │  API 路由层 (Routes)                                │ │   │
│  │  │  - 请求验证、响应序列化、错误处理                    │ │   │
│  │  └────────────────────────────────────────────────────┘ │   │
│  │  ┌────────────────────────────────────────────────────┐ │   │
│  │  │  业务服务层 (Services)                              │ │   │
│  │  │  - ReservationService: 预约业务逻辑                 │ │   │
│  │  │  - AuthService: 认证授权                           │ │   │
│  │  │  - AdminService: 管理功能                          │ │   │
│  │  │  - AssistantService: 智能助手                      │ │   │
│  │  └────────────────────────────────────────────────────┘ │   │
│  │  ┌────────────────────────────────────────────────────┐ │   │
│  │  │  领域模型层 (Domain)                                │ │   │
│  │  │  - User, StudyRoom, Seat, Reservation 等实体       │ │   │
│  │  └────────────────────────────────────────────────────┘ │   │
│  │  ┌────────────────────────────────────────────────────┐ │   │
│  │  │  仓储层 (Repository)                                │ │   │
│  │  │  - InMemoryRepositor用）           │ │   │
│  │  │  - SQLAlchemyRepository: 数据库实现（生产用）       │ │   │
│  │  └────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  基础设施层 (Infrastructure)                             │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │ 缓存      │ │ 定时任务  │ │ 日志      │ │ 监控      │  │   │
│  │  │ (Redis)  │ │(Scheduler)│ │ (Loguru) │ │(Prometheus)│  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      数据持久层 (Data)                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ MySQL/SQLite │  │     Redis     │  │  LLM API     │          │
│  │   (主数据库)  │  │  (缓存/锁)    │  │  (智能助手)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 核心设计模式

#### 2.2.1 仓储模式 (Repository Pattern)

**目的**: 将数据访问逻辑与业务逻辑分离，提供统一的数据访问接口。

**实现**:
- 定义统一的 Repository 接口
- 提供 InMemoryRepository（测试用）和 SQLAlchemyRepository（生产用）两种实现
- 业务层只依赖接口，不依赖具体实现

**优势**:
- 便于单元测试（使用内存实现）
- 便于切换数据源
- 业务逻辑与数据访问解耦

#### 2.2.2 依赖注入 (Dependency Injection)

**目的**: 降低模块间耦合，提高可测试性。

**实现**:
- 使用 ServiceContainer 管理所有服务实例
- 通过构造函数注入依赖
- 应用启动时构建依赖图

**示例**:
```python
@dataclass
class ServiceContainer:
    repo: object
    cache: CacheClient
    reservation_service: ReservationService
    auth_service: AuthServic  # ... 其他服务
```

#### 2.2.3 策略模式 (Strategy Pattern)

**目的**: 定义一系列算法，让它们可以互相替换。

**应用场景**:
- 智能助手的意图识别：LLM 优先，规则兜底
- 缓存策略：Redis 可用时使用，不可用时降级

#### 2.2.4 工厂模式 (Factory Pattern)

**目的**: 封装对象创建逻辑。

**应用**:
- `create_app()`: 创建 FastAPI 应用实例
- `build_container()`: 创建服务容器
- `build_repository()`: 根据配置创建仓储实例

### 2.3 分层职责

| 层次 | 职责 | 技术 |
|------|------|------|
| 表现层 | 用户交互、数据展示 | Vue 3, Element Plus |
| API 层 | 请求路由、参数验证、响应序列化 | FastAPI, Pydantic |
| 服务层 | 业务逻辑、流程编排 | Python Services |
| 领域层 | 领域模型、业务规则 | Domain Entities |
| 仓储层 | 数据访问抽象 | Repository Interface |
| 持久层 | 数据存储 | SQLAlchemy, MySQL |
| 基础设施层 | 缓存、日志、监控 | Redis, Loguru, Prometheus |

---

## 3. 后端架构详解

### 3.1 目录结构

```
backend/
├── app/
│   ├── core/                    # 核心模块
│   │   ├── __init__.py
│   │   ├── config.py           # 配置管理
│   │   ├── container.py        # 依赖注入容器
│   │   └── app_factory.py      # 应用工厂
│   ├── api/                     # API 路由
│   │   ├── __init__.py
│   │   ├── routes.py           # 路由定义
│   │   └── metrics.py          # 监控指标
│   ├── domain.py                # 领域模型
│   ├── repository.py            # 仓储接口和内存实现
│   ├── database.py              # SQLAlchemy 实现
│   ├── services.py              # 业务服务
│   ├── schemas.py               # Pydantic 模型
│   ├── security.py              # 认证和安全
│   ├── permissions.py           # 权限定义
│   ├── scheduler.py             # 定时任务
│   ├── llm.py                   # 智能助手
│   ├── cache.py                 # 缓存客户端
│   ├── distributed_lock.py      # 分布式锁
│   ├── rate_limit.py            # 限流
│   ├── logging_config.py        # 日志配置
│   ├── metrics.py               # Prometheus 指标
│   ├── exceptions.py            # 异常定义
│   └── main.py                  # 应用入口
├── tests/                       # 测试代码
│   ├── test_api.py             # API 测试
│   ├── test_services.py        # 服务测试
│   ├── test_repository.py      # 仓储测试
│   ├── test_integration.py     # 集成测试
│   ├── test_concurrent.py      # 并发测试
│   └── test_security.py        # 安全测试
├── alembic/                     # 数据库迁移
│   ├── versions/               # 迁移脚本
│   └── env.py                  # Alembic 配置
├── requirements.txt             # Python 依赖
├── pytest.ini                   # pytest 配置
└── generate_api_docs.py         # API 文档生成
```

### 3.2 核心模块详解

#### 3.2.1 配置管理 (config.py)

**职责**: 统一管理应用配置，支持多环境配置。

**特性**:
- 支持 `.env` 文件配置
- 支持环境变量覆盖
- 支持多环境配置（dev/test/prod）
- 生产环境安全检查

**配置加载顺序**:
1. 读取 `.env` 基础配置
2. 读取 `.env.{APP_ENV}` 环境特定配置
3. 环境变量覆盖（最高优先级）

**关键配置项**:
```python
@dataclass(frozen=True)
class Settings:
    app_env: str = "dev"                    # 应用环境
    repository_mode: str = "sqlalchemy"     # 仓储模式
    database_url: str = "..."               # 数据库连接
    enable_scheduler: bool = True           # 是否启用定时任务
    session_ttl_minutes: int = 1440         # 会话过期时间
    jwt_secret: str = "..."                 # JWT 密钥
    jwt_issuer: str = "seat-reservation"    # JWT 签发者
    log_level: str = "INFO"                 # 日志级别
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

#### 3.2.2 依赖注入容器 (container.py)

**职责**: 管理所有服务实例，实现依赖注入。

**服务清单**:
- `repo`: 数据仓储（InMemory 或 SQLAlchemy）
- `cache`: Redis 缓存客户端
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
    intent_provider = build_intent_provider_from_env()
    
    # 3. 构建服务（注入依赖）
    return ServiceContainer(
        repo=repo,
        cache=cache,
        reservation_service=ReservationService(repo, lock=lock),
        auth_service=AuthService(repo, cache=cache, ...),
        # ... 其他服务
    )
```

#### 3.2.3 应用工厂 (app_factory.py)

**职责**: 创建和配置 FastAPI 应用实例。

**配置内容**:
1. **CORS 中间件**: 允许前端跨域请求
2. **请求日志中间件**: 记录所有 API 请求
3. **Prometheus 中间件**: 收集性能指标
4. **超时中间件**: 防止请求长时间阻塞
5. **限流中间件**: 防止 API 滥用
6. **异常处理器**: 统一错误响应格式
7. **定时任务**: 启动 APScheduler

**中间件执行顺序**:
```
请求 → CORS → 日志 → Prometheus → 超时 → 限流 → 路由处理 → 响应
```

### 3.3 领域模型 (domain.py)

**设计原则**: 使用不可变数据类（`@dataclass(frozen=True)`），确保领域对象的一致性。

**核心实体**:

```python
@dataclass(frozen=True)
class User:
    """用户实体"""
    id: int
    username: str
    password: str                    # 哈希后的密码
    department_id: int
    roles: tuple[str, ...] = ("student",)
    real_name: str = ""
    user_type: str = "STUDENT"       # STUDENT/ADMIN
    status: str = ENABLED
    credit_score: int = 100

@dataclass(frozen=True)
class StudyRoom:
    """自习室实体"""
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
    """座位实体"""
    id: int
    room_id: int
    seat_no: str
    near_power: bool = False
    near_window: bool = False
    status: str = ENABLED

@dataclass
class Reservation:
    """预约实体（可变）"""
    id: int
    student_id: int
    seat_id: int
    room_id: int
    start_at: datetime
    end_at: datetime
    status: str = "PENDING_SIGN_IN"  # 预约状态
```

**状态定义**:
- `ENABLED`: 启用
- `DISABLED`: 停用
- `DELETED`: 已删除

**预约状态流转**:
```
PENDING_SIGN_IN → SIGNED_IN → COMPLETED
                ↓
        CANCELLED_BY_STUDENT
                ↓
        CANCELLED_BY_SYSTEM
```


### 3.4 仓储层 (repository.py & database.py)

#### 3.4.1 仓储接口设计

**职责**: 定义统一的数据访问接口，隔离业务逻辑与数据存储。

**核心方法**:

```python
class Repository:
    # 用户相关
    def get_user(self, user_id: int) -> User | None
    def get_user_by_username(self, username: str) -> User | None
    def authenticate_user(self, username: str, password: str) -> User | None
    def create_user(...) -> User
    def update_user(...) -> User | None
    def list_users() -> list[User]
    
    # 会话相关
    def create_session(user_id: int, created_at, expires_at) -> str
    def get_user_by_token(token: str, now: datetime) -> User | None
    
    # 权限相关
    def get_permissions_for_user(user_id: int) -> list[str]
    def list_roles() -> dict[str, list[str]]
    def update_role_permissions(role: str, permissions: list[str])
    def update_user_roles(user_id: int, roles: list[str])
    
    # 自习室相关
    def get_room(room_id: int) -> StudyRoom | None
    def list_rooms() -> list[StudyRoom]
    def create_room(room: StudyRoom) -> StudyRoom
    def update_room(room_id: int, room: StudyRoom) -> StudyRoom | None
    def update_room_status(room_id: int, status: str) -> StudyRoom | None
    
    # 座位相关
    def get_seat(seat_id: int) -> Seat | None
    def list_seats() -> list[Seat]
    def list_seats_by_room(room_id: int) -> list[Seat]
    def create_seat(seat: Seat) -> Seat
    def update_seat(seat_id: int, seat: Seat) -> Seat | None
    def update_seat_status(seat_id: int, status: str) -> Seat | None
    
    # 预约相关
    def has_reservation_overlap(seat_id: int, start_at, end_at) -> bool
    def get_conflicted_seat_ids(start_at, end_at) -> set[int]
    def create_reservation(reservation, slots) -> Reservation
    def get_reservation(reservation_id: int) -> Reservation | None
    def list_reservations_by_student(student_id: int) -> list[Reservation]
    def cancel_reservation(reservation_id: int, status: str) -> Reservation | None
    def update_reservation_status(reservation_id: int, status: str)
    def list_pending_reservations() -> list[Reservation]
    
    # 签到相关
    def create_or_update_sign_code(room_id: int, sign_date, code: str)
    def get_sign_code(room_id: int, sign_date)
    
    # 违约相关
    def create_violation(violation) -> ViolationRecord
    def list_violations() -> list[ViolationRecord]
    
    # 通知相关
    def has_notification(reservation_id: int, notification_type: str) -> bool
    def create_notification(notification) -> NotificationRecord
    def list_notifications_by_receiver(receiver_id: int)
    def list_all_notifications(receiver_id, notification_type)
    
    # 审计日志
    def create_audit_log(audit_log: AuditLogRecord)
    def list_audit_logs(actor_id, action)
    
    # 系统参数
    def list_system_parameters() -> dict[str, str]
    def update_system_parameter(key: str, value: str)
```

#### 3.4.2 InMemoryRepository 实现

**用途**: 测试环境，快速启动，无需数据库。

**特点**:
- 使用 Python 字典存储数据
- 使用 `threading.RLock` 保证线程安全
- 自动生成 ID（使用计数器）
- 支持完整的 CRUD 操作

**数据结构**:
```python
@dataclass
class InMemoryData:
    users: dict[int, User] = field(default_factory=dict)
    rooms: dict[int, StudyRoom] = field(default_factory=dict)
    seats: dict[int, Seat] = field(default_factory=dict)
    reservations: dict[int, Reservation] = field(default_factory=dict)
    reservation_slots: dict[int, ReservationSlot] = field(default_factory=dict)
    opening_rules: dict[int, OpeningRule] = field(default_factory=dict)
    sign_codes: dict[tuple[int, date], RoomSignCode] = field(default_factory=dict)
    violations: dict[int, ViolationRecord] = field(default_factory=dict)
    notifications: dict[int, NotificationRecord] = field(default_factory=dict)
    sessions: dict[str, SessionRecord] = field(default_factory=dict)
    role_permissions: dict[str, list[str]] = field(default_factory=dict)
    system_parameters: dict[str, str] = field(default_factory=dict)
    audit_logs: dict[int, AuditLogRecord] = field(default_factory=dict)
```

**并发控制**:
```python
class InMemoryRepository:
    def __init__(self):
        self.data = InMemoryData()
        self._lock = RLock()  # 可重入锁
    
    def create_reservation(self, reservation, slots):
        with self._lock:  # 加锁保证原子性
            # 检查冲突
            if self.has_reservation_overlap(...):
                raise ValueError("slot_conflict")
            # 创建预约
            # ...
```

##.3 SQLAlchemyRepository 实现

**用途**: 生产环境，持久化存储。

**特点**:
- 使用 SQLAlchemy 2.0 ORM
- 支持 MySQL 和 SQLite
- 连接池管理
- 事务支持
- 并发控制

**数据库模型定义**:
```python
class Base(DeclarativeBase):
    pass

class UserModel(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    department_id: Mapped[int] = mapped_column(Integer)
    roles: Mapped[str] = mapped_column(String(255), default="student")
    real_name: Mapped[str] = mapped_column(String(64), default="")
    user_type: Mapped[str] = mapped_column(String(32), default="STUDENT")
    status: Mapped[str] = mapped_column(String(32), default=ENABLED)

class ReservationSlotModel(Base):
    __tablename__ = "reservation_slots"
    __table_args__ = (
        UniqueConstraint("seat_id", "slot_start", name="uq_reservation_slot_seat_start"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_id: Mapped[int] = mapped_column(ForeignKey("reservations.id"))
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id"))
    slot_start: Mapped[datetime] = mapped_column(DateTime)
    slot_end: Mapped[datetime] = mapped_column(DateTime)
```

**连接池配置**:
```python
def __init__(self, database_url: str):
    engine_kwargs = {}
    
    if database_url.startswith("sqlite"):
        # SQLite 配置
        connect_args = {"check_same_thread": False, "timeout": 10}
        engine_kwargs["connect_args"] = connect_args
    else:
        # MySQL/PostgreSQL 连接池配置
        engine_kwargs.update({
            "pool_size": 20,           # 连接池大小
            "max_overflow": 10,        # 最大溢出连接数
            "pool_pre_ping": True,     # 连接前检查
            "pool_recycle": 3600,      # 连接回收时间（秒）
        })
        
        if database_url.startswith("mysql"):
            engine_kwargs["connect_args"] = {
                "connect_timeout": 10,
                "read_timeout": 30,
                "write_timeout": 30,
            }
    
    self.engine = create_engine(database_url, **engine_kwargs)
    Base.metadata.create_all(self.engine)
    self.SessionLocal = sessionmaker(self.engine, expire_on_commit=False)
    self._write_lock = RLock()  # 写操作锁
```

**并发控制策略**:
1. **数据库唯一约束**: `reservation_slots` 表的 `(seat_id, slot_start)` 唯一约束
2. **应用层锁**: 使用 `RLock` 保护写操作
3. **事务管理**: 使用 SQLAlchemy 事务确保原子性
4. **冲突重试**: 捕获 `IntegrityError` 并转换为业务异常

```python
def create_reservation(self, reservation, slots):
    with self._write_lock:  # 应用层锁
        # 先检查冲突（减少数据库压力）
        if self.has_reservation_overlap(...):
            raise ValueError("slot_conflict")
        
        with self._session() as session:
            try:
                # 创建预约
                model = ReservationModel(...)
                session.add(model)
                session.flush()
                
                # 创建时间段（数据库唯一约束保护）
                for slot in slots:
                    slot_model = ReservationSlotModel(...)
                    session.add(slot_model)
                    session.flush()
                
                session.commit()
                return _to_reservation(model)
            except IntegrityError as exc:
                session.rollback()
                raise ValueError("slot_conflict") from exc
```

### 3.5 业务服务层 (services.py)

#### 3.5.1 ReservationService - 预约服务

**职责**: 处理座位预约相关的业务逻辑。

**核心方法**:

```python
class ReservationService:
    def __init__(self, repo, lock: DistributedLock):
        self.repo = repo
        self.lock = lock
    
    def search_available_seats(
        self, 
        student_id: int,
        start_at: datetime,
        end_at: datetime,
        near_power: bool | None = None,
        near_window: bool | None = None
    ) -> list[Seat]:
        """搜索可用座位"""
        # 1. 验证时间范围（不超过4小时）
        # 2. 获取所有座位
        # 3. 过滤已被预约的座位
        # 4. 过滤不在开放时间的座位
        # 5. 检查院系权限
        # 6. 按座位属性筛选
        # 7. 返回可用座位列表
    
    def create_reservation(
        self,
        student_id: int,
        seat_id: int,
        start_at: datetime,
        end_at: datetime
    ) -> Reservation:
        """创建预约"""
        # 1. 验证时间范围
        # 2. 获取座位和自习室信息
        # 3. 检查开放时间
        # 4. 检查院系权限
        # 5. 使用分布式锁防止并发冲突
        # 6. 创建预约和时间段
        # 7. 返回预约信息
    
    def cancel_reservation(
        self,
        reservation_id: int,
        student_id: int
    ) -> Reservation:
        """取消预约"""
        # 1. 获取预约信息
        # 2. 验证权限（只能取消自己的预约）
        # 3. 验证状态（只能取消未签到的预约）
        # 4. 更新预约状态
        # 5. 删除时间段占用
    
    def list_student_reservations(
        self,
        student_id: int,
        status_filter: str | None = None
    ) -> list[Reservation]:
        """查询学生预约记录"""
        # 1. 获取学生所有预约
        # 2. 按状态筛选
        # 3. 按时间排序
        # 4. 返回预约列表
```

**业务规则**:
1. **预约时长限制**: 单次预约不超过 4 小时
2. **开放时间检查**: 只能预约开放时间内的座位
3. **院系权限**: 院系专用自习室只能本院系学生预约
4. **冲突检测**: 同一座位同一时间段只能被一个人预约
5. **状态流转**: 预约状态按规定流程流转

**分布式锁使用**:
```python
def create_reservation(self, ...):
    lock_key = f"reservation:seat:{seat_id}"
    
    with self.lock.acquire(lock_key, timeout=5.0):
        # 在锁保护下创建预约
        # 防止并发创建导致冲突
        reservation = self.repo.create_reservation(...)
    
    return reservation
```

#### 3.5.2 AuthService - 认证服务

**职责**: 处理用户认证、授权、会话管理。

**核心方法**:

```python
class AuthService:
    def __init__(
        self,
        repo,
        session_ttl_minutes: int = 120,
        jwt_secret: str = "...",
        jwt_issuer: str = "seat-reservation",
        cache: CacheClient = None
    ):
        self.repo = repo
        self.session_ttl_minutes = session_ttl_minutes
        self.jwt_secret = jwt_secret
        self.jwt_issuer = jwt_issuer
        self.cache = cache
    
    def login(self, username: str, password: str) -> tuple[str, User]:
        """用户登录"""
        # 1. 验证用户名密码
        # 2. 创建会话记录
        # 3. 生成 JWT token
        # 4. 返回 token 和用户信息
    
    def get_current_user(self, token: str) -> User:
        """获取当前用户"""
        # 1. 解析 JWT token
        # 2. 验证 token 有效性
        # 3. 从数据库获取用户信息
        # 4. 检查会话是否过期
        # 5. 返回用户信息
    
    def get_permissions(self, user_id: int) -> list[str]:
        """获取用户权限列表"""
        # 1. 尝试从缓存获取
        # 2. 缓存未命中则从数据库查询
        # 3. 根据用户角色聚合权限
        # 4. 写入缓存
        # 5. 返回权限列表
```

**JWT Token 结构**:
```json
{
  "sub": "1",              // 用户ID
  "username": "student001",
  "iss": "seat-reservation",
  "iat": 1713513600,       // 签发时间
  "exp": 1713520800        // 过期时间
}
```

**会话管理**:
- 使用数据库存储会话记录
- JWT token 包含用户基本信息
- 每次请求验证 token 和会话有效性
- 会话过期自动清理

**权限缓存**:
```python
def get_permissions(self, user_id: int) -> list[str]:
    cache_key = f"permissions:user:{user_id}"
    
    # 尝试从缓存获取
    cached = self.cache.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # 从数据库查询
    permissions = self.repo.get_permissions_for_user(user_id)
    
    # 写入缓存（5分钟过期）
    self.cache.set(cache_key, json.dumps(permissions), ttl=300)
    
    return permissions
```

#### 3.5.3 AdminService - 管理服务

**职责**: 处理自习室、座位等管理功能。

**核心方法**:
- `create_room()`: 创建自习室
- `update_room()`: 更新自习室信息
- `update_room_status()`: 更新自习室状态
- `create_seat()`: 创建座位
- `update_seat()`: 更新座位信息
- `update_seat_status()`: 更新座位状态
- `update_opening_rule()`: 更新开放时间规则

**缓存失效**:
```python
def update_room(self, room_id: int, ...):
    # 更新数据库
    room = self.repo.update_room(room_id, ...)
    
    # 清除相关缓存
    self.cache.delete(f"room:{room_id}")
    self.cache.delete_pattern("rooms:*")
    
    return room
```

#### 3.5.4 SignInService - 签到服务

**职责**: 处理签到码生成和签到验证。

**签到码生成**:
```python
def generate_sign_code(self, room_id: int, sign_date: date) -> str:
    """生成签到码（6位数字）"""
    code = f"{random.randint(100000, 999999)}"
    self.repo.create_or_update_sign_code(room_id, sign_date, code)
    return code
```

**签到验证**:
```python
def sign_in(self, reservation_id: int, code: str) -> Reservation:
    # 1. 获取预约信息
    # 2. 验证预约状态
    # 3. 获取当天签到码
    # 4. 验证签到码
    # 5. 更新预约状态为已签到
```

#### 3.5.5 NotificationService - 通知服务

**职责**: 生成和管理系统通知。

**通知类型**:
- `BEFORE_RESERVATION`: 预约前提醒（15分钟前）
- `LATE_SIGN_IN`: 迟到提醒（预约后10分钟）
- `AUTO_CANCEL`: 自动取消通知

**通知生成**:
```python
def generate_before_and_late_notifications(self):
    """生成预约前和迟到提醒"""
    now = datetime.now()
    reservations = self.repo.list_pending_reservations()
    
    for reservation in reservations:
        # 预约前15分钟提醒
        if (reservation.start_at - now).total_seconds() <= 900:
            if not self.repo.has_notification(reservation.id, "BEFORE_RESERVATION"):
                self._create_notification(reservation, "BEFORE_RESERVATION", ...)
        
        # 预约后10分钟迟到提醒
        if (now - reservation.start_at).total_seconds() >= 600:
            if not self.repo.has_notification(reservation.id, "LATE_SIGN_IN"):
                self._create_notification(reservation, "LATE_SIGN_IN", ...)
```


#### 3.5.6 AssistantService - 智能助手服务

**职责**: 处理自然语言交互，提供智能推荐。

**架构**: LLM 优先，规则兜底

```python
class AssistantService:
    def __init__(self, repo, intent_provider: IntentProvider | None):
        self.repo = repo
        self.intent_provider = intent_provider
    
    def chat(self, student_id: int, message: str) -> dict:
        """处理用户消息"""
        # 1. 尝试使用 LLM 解析意图
        if self.intent_provider:
            try:
                intent = self.intent_provider.parse_intent(message)
                return self._handle_intent(student_id, intent)
            except Exception as e:
                logger.warning(f"LLM 解析失败，回退到规则: {e}")
        
        # 2. 回退到基于规则的解析
        return self._handle_by_rules(student_id, message)
```

**支持的意图**:
- `SEARCH_SEATS`: 搜索座位
- `VIEW_RESERVATIONS`: 查看预约
- `CANCEL_RESERVATION`: 取消预约
- `GENERAL_QUESTION`: 一般问题

**LLM 配置**:
```yaml
# config/llm.yaml
intent_provider:
  type: openai_compatible
  base_url: https://api.openai.com/v1
  api_key: ${OPENAI_API_KEY}
  model: gpt-4
  temperature: 0.7
  max_tokens: 500
```

#### 3.5.7 AgentReservationService - Agent 自动预约

**职责**: 基于自然语言自动完成预约流程。

**工作流程**:
1. **预览模式**: 解析需求，返回推荐座位列表
2. **确认模式**: 用户确认后创建预约
3. **自动确认模式**: 直接创建预约（需配置）

```python
def preview_auto_reservation(self, student_id: int, message: str):
    """预览自动预约"""
    # 1. 使用 LLM 解析需求
    intent = self.intent_provider.parse_intent(message)
    
    # 2. 提取时间和偏好
    start_at, end_at = self._extract_time_range(intent)
    near_power, near_window = self._extract_preferences(intent)
    
    # 3. 搜索可用座位
    seats = self.reservation_service.search_available_seats(...)
    
    # 4. 返回推荐列表
    return {
        "candidates": seats[:3],  # 最多3个推荐
        "preview_id": uuid.uuid4().hex,
    }

def confirm_auto_reservation(self, student_id: int, preview_id: str, seat_id: int):
    """确认并创建预约"""
    # 从缓存获取预览信息
    preview = self.cache.get(f"preview:{preview_id}")
    
    # 创建预约
    reservation = self.reservation_service.create_reservation(...)
    
    return reservation
```

### 3.6 定时任务 (scheduler.py)

**职责**: 执行周期性任务。

**使用**: APScheduler

**任务列表**:

| 任务 | 频率 | 说明 |
|------|------|------|
| 生成提醒通知 | 每分钟 | 预约前15分钟提醒、迟到提醒 |
| 自动取消预约 | 每分钟 | 预约后15分钟未签到自动取消 |

**实现**:
```python
def create_background_scheduler(
    notification_service: NotificationService,
    sign_service: SignInService
) -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    
    # 每分钟生成提醒通知
    scheduler.add_job(
        notification_service.generate_before_and_late_notifications,
        trigger="interval",
        minutes=1,
        id="generate_notifications",
    )
    
    # 每分钟检查并自动取消
    scheduler.add_job(
        sign_service.auto_cancel_expired_reservations,
        trigger="interval",
        minutes=1,
        id="auto_cancel",
    )
    
    return scheduler
```

**启动控制**:
- 通过 `ENABLE_SCHEDULER` 环境变量控制
- 测试环境默认关闭
- 生产环境默认开启

### 3.7 安全模块

#### 3.7.1 密码安全 (security.py)

**哈希算法**: PBKDF2-SHA256

```python
def hash_password(password: str) -> str:
    """哈希密码"""
    return pbkdf2_sha256.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    return pbkdf2_sha256.verify(password, hashed)
```

**特点**:
- 自动加盐
- 迭代次数: 290（默认）
- 抗彩虹表攻击

#### 3.7.2 JWT 认证

**生成 Token**:
```python
def issue_jwt(user_id: int, username: str, secret: str, issuer: str, ttl_minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "iss": issuer,
        "iat": now,
        "exp": now + timedelta(minutes=ttl_minutes),
    }
    return jwt.encode(payload, secret, algorithm="HS256")
```

**验证 Token**:
```python
def decode_jwt(token: str, secret: str, issuer: str) -> dict:
    try:
        payload = jwt.ode(
            token,
            secret,
            algorithms=["HS256"],
            issuer=issuer,
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token 已过期")
    except jwt.InvalidTokenError:
        raise ValueError("Token 无效")
```

#### 3.7.3 权限控制 (permissions.py)

**权限定义**:
```python
# 学生权限
STUDENT_PERMISSIONS = [
    "reservation:create",
    "reservation:view_own",
    "reservation:cancel_own",
    "seat:search",
    "notification:view_own",
]

# 管理员ERMISSIONS = STUDENT_PERMISSIONS + [
    "room:create",
    "room:update",
    "room:delete",
    "seat:create",
    "seat:update",
    "seat:delete",
    "violation:view_all",
    "notification:view_all",
]

# 系统管理员权限
SYSADMIN_PERMISSIONS = ADMIN_PERMISSIONS + [
    "user:create",
    "user:update",
    "user:delete",
    "rbac:manage",
    "audit:view",
    "system:configure",
]
```

**权限检查**:
```python
def require_permission(authorization: str | None, permission: str):
    """检查权限装饰器"""
    user = current_user(authorization)
    permissions = auth_service.get_permissions(user.id)
    
    if permission not in permissions:
        raise ReservationError("无权限访问该接口", 403)
    
    return user
```

### 3.8 缓存策略 (cache.py)

**实现**: Redis

**缓存内容**:
- 用户权限列表（5分钟）
- 自习室列表（10分钟）
- 座位列表（10分钟）

**缓存客户端**:
```python
class CacheClient:
    def __init__(self, redis_url: str | None):
        if redis_url:
            self.client = redis.from_url(redis_url)
            self.enabled = True
        else:
            self.client = None
            self.enabled = False
    
    def get(self, key: str) -> str | None:
        if not self.enabled:
            return None
        return self.client.get(key)
    
    def set(self, key: str, value: str, ttl: int = 300):
        if not self.enabled:
            return
        self.client.setex(key, ttl, value)
    
    def delete(self, key: str):
        if not self.enabled:
            return
        self.client.delete(key)
    
    dattern(self, pattern: str):
        if not self.enabled:
            return
        keys = self.client.keys(pattern)
        if keys:
            self.client.delete(*keys)
```

**缓存失效策略**:
- 数据更新时主动失效
- 使用模式匹配批量失效
- 设置合理的 TTL

### 3.9 分布式锁 (distributed_lock.py)

**用途**: 防止并发预约冲突

**实现**: Redis 分布式锁

```python
class DistributedLock:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.enabled = redis_client is not None
    
    @contextmanager
    def acquire(self, key: str, timeout: float = 5.0):
        if not self.enabled      yield  # 降级为无锁模式
            return
        
        lock_key = f"lock:{key}"
        lock_value = str(uuid.uuid4())
        
        # 尝试获取锁
        acquired = self.redis.set(
            lock_key,
            lock_value,
            nx=True,  # 只在键不存在时设置
            ex=int(timeout)  # 过期时间
        )
        
        if not acquired:
            raise ValueError("获取锁失败，请稍后重试")
        
        try:
            yield
        finally:
            # 释放锁（检查值防止误删）
            script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            self.redis.eval(script, 1, lock_key, lock_value)
```

**使用场景**:
```python
# 预约时使用分布式锁
lock_key = f"reservation:seat:{seat_id}"
with self.lock.acquire(lock_key, timeout=5.0):
    reservation = self.repo.create_reservation(...)
```

---

## 4. 前端架构详解

详细版本见 [docs/architecture/03-frontend-architecture.md](architecture/03-frontend-architecture.md)。本节给出总览。

### 4.1 目录与职责划分

前端代码位于 `frontend/src`，当前按以下方式组织：

```text
frontend/src/
├── api/              # 统一 HTTP 封装与领域 API
├── components/       # 布局、通用组件、业务组件
├── features/         # 可脱离 UI 单独测试的纯逻辑
├── stores/           # Pinia 全局状态
├── views/            # 学生端、管理端页面
├── types/            # TypeScript 类型
├── App.vue           # 根组件
├── main.ts           # 应用入口
├── navigation.ts     # 菜单与默认首页规则
└── router.ts         # 路由与守卫
```

这套组织方式的核心目标是：

- 页面负责交互编排
- API 层负责通信
- Store 只保留最小全局状态
- 纯业务逻辑拆到 `features/` 便于测试

### 4.2 启动流程

应用启动顺序如下：

```text
main.ts
  → 创建 Vue 应用
  → 注册 Pinia / Router / Element Plus
  → 注册图标
  → 恢复本地登录态
  → 挂载 App.vue
```

`App.vue` 根据“是否登录 + 是否为登录页”决定展示：

- 登录页
- 统一业务外壳 `AppShell`

### 4.3 HTTP 与 API 封装

`frontend/src/api/http.ts` 提供统一请求入口，负责：

- 注入 Bearer Token
- 统一处理错误
- 组装查询参数
- 解析统一响应包裹
- 自动取消重复请求

请求去重基于 `AbortController`，能减少座位查询和列表筛选中的重复请求覆盖问题。

接口按领域拆分为：

- `auth.ts`
- `reservations.ts`
- `admin.ts`
- `assistant.ts`

并通过 `api.ts` 聚合为统一出口。

### 4.4 路由与权限控制

路由集中定义于 `router.ts`，页面通过 `meta.roles` 声明所需角色：

- 学生端：`student`
- 管理端：`admin` / `sysadmin`
- 系统配置：`sysadmin`

前置守卫会：

1. 未登录时跳转登录页
2. 已登录访问登录页时跳转默认首页
3. 角色不匹配时回退到对应角色首页

### 4.5 状态管理

当前核心全局状态只保留在 `stores/auth.ts` 中，包含：

- 访问令牌
- 用户基本信息
- 角色
- 权限
- 信用分

状态会同步写入 `localStorage`，刷新后自动恢复。

### 4.6 页面与组件设计

学生端页面关注：

- 座位查询
- 当前预约与历史记录
- 签到
- 通知
- 智能助手

管理端页面关注：

- 自习室与座位维护
- 开放规则
- 通知与违约记录
- 审计日志
- 用户与 RBAC
- 系统参数

统一布局由 `AppShell.vue` 提供，并兼顾桌面端侧边栏和移动端底部导航。

## 5. 数据库设计

详细版本见 [docs/architecture/04-database-design.md](architecture/04-database-design.md)。本节给出总览。

### 5.1 存储方案

系统采用：

- **开发环境**: SQLite
- **生产环境**: MySQL
- **ORM/迁移**: SQLAlchemy + Alembic
- **缓存/锁**: Redis

当前核心业务数据共 13 张表，覆盖用户、资源、预约、通知、违约、审计、权限与系统参数。

### 5.2 核心表

| 领域 | 关键表 | 说明 |
|------|--------|------|
| 用户与权限 | `users`, `sessions`, `role_permissions` | 登录、角色、权限、会话 |
| 自习室资源 | `study_rooms`, `seats`, `opening_rules`, `room_sign_codes` | 房间、座位、开放规则、签到码 |
| 预约履约 | `reservations`, `reservation_slots`, `violation_records` | 预约事实、时间片、违约记录 |
| 通知审计 | `notifications`, `audit_logs`, `system_parameters` | 提醒、留痕、系统配置 |

### 5.3 关键约束

- `users.username` 唯一
- `reservation_slots(seat_id, slot_start)` 唯一
- 主要业务表之间通过外键建立关联

其中 `reservation_slots` 的唯一约束是冲突控制的关键基础。

### 5.4 迁移策略

主线迁移为：

1. `20260414_000001_initial_schema`
2. `20260415_000002_add_indexes`
3. `20260419_000003_add_credit_score`

通过 `alembic upgrade head` 可将数据库推进到最新结构。

## 6. 核心技术栈

### 6.1 前端

- Vue 3 + TypeScript
- Vite
- Pinia
- Vue Router
- Element Plus
- ECharts
- Vitest

### 6.2 后端

- Python 3.11+
- FastAPI
- SQLAlchemy 2.0
- Alembic
- Pydantic 2
- APScheduler
- Loguru

### 6.3 基础设施

- SQLite / MySQL
- Redis
- DevCloud / GitHub Actions
- Docker / Docker Compose

## 7. 关键技术实现

### 7.1 认证与授权

- 登录接口签发 JWT
- 会话信息写入 `sessions`
- 路由与接口层同时做角色权限控制

### 7.2 预约冲突控制

- 业务服务层负责时间校验
- `reservation_slots` 负责时间片冲突判断
- Redis 锁用于降低并发重复下单风险

### 7.3 自动任务

APScheduler 定时执行：

- 预约提醒
- 迟到提醒
- 超时未签到自动取消
- 违约记录生成

### 7.4 智能助手

系统支持两种智能能力：

- 问答式助手：自然语言查询空座与预约信息
- Agent 自动预约：解析需求、生成候选方案、支持确认后下单

## 8. 部署架构

### 8.1 部署形态

```text
浏览器
  ↓
前端静态资源（Vite 构建产物 / Nginx）
  ↓
FastAPI 应用
  ↓
MySQL / SQLite + Redis
```

### 8.2 相关文档

- `docs/MYSQL_PRODUCTION_SETUP.md`
- `docs/DEVCLOUD_PIPELINE.md`
- `docs/CI_CD.md`
- `docs/BACKUP_RECOVERY.md`

## 9. 开发指南

### 9.1 后端

```bash
cd backend
pip install -r requirements.txt
python3 -m alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

### 9.2 前端

```bash
cd frontend
npm install
npm run dev
```

### 9.3 环境变量

常用配置项包括：

- `DATABASE_URL`
- `JWT_SECRET`
- `REDIS_URL`
- `VITE_API_BASE_URL`

## 10. 性能优化

当前已落地的优化点包括：

- 前端重复请求自动取消
- 预约与座位查询索引
- Redis 缓存与分布式锁
- 分页和条件筛选
- 读写逻辑分层，便于后续扩展

## 11. 安全设计

系统主要安全机制如下：

- 密码哈希存储
- JWT 鉴权
- 路由与接口双重权限校验
- ORM 参数化查询防 SQL 注入
- 管理动作审计日志
- 生产环境配置校验

## 12. 测试策略

### 12.1 后端测试

后端以 `pytest` 为主，覆盖：

- API 测试
- 服务测试
- 仓储测试
- 集成测试
- 并发测试
- 安全测试

### 12.2 前端测试

前端以 `Vitest` 为主，覆盖：

- 导航规则
- 表单校验
- 纯业务逻辑
- 智能助手页面基础交互

### 12.3 文档与实现一致性

本次整理后，建议以后按以下顺序维护：

1. 先更新代码与迁移
2. 再更新 `docs/architecture/*`
3. 最后同步 `docs/TECHNICAL_ARCHITECTURE.md`
