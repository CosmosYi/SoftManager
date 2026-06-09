# 自习座位预约系统后端

当前后端已经从早期课程原型推进到完整课程版基础实现，覆盖学生端、管理端、RBAC、签到、通知、违约、审计日志、智能助手和 Agent 自动预约。

当前测试状态：

- 后端：`121 passed, 7 skipped`

## 运行测试

```bash
cd backend
python3.11 -m pytest -q
```

后端依赖要求 Python 3.11+。如果本机 `python3` 仍指向 3.9，请先切换解释器或使用虚拟环境。

## 启动服务

```bash
cd backend
uvicorn app.main:app --reload
```

启动后访问：

```text
http://127.0.0.1:8000/docs
```

课程演示页：

```text
http://127.0.0.1:8000/demo
```

## 仓库模式

默认使用 SQLAlchemy + SQLite，适合本地开发和持久化验证：

```bash
uvicorn app.main:app --reload
```

显式指定仓库和数据库：

```bash
SEAT_REPOSITORY=sqlalchemy DATABASE_URL=sqlite:///./seat_reservation.db uvicorn app.main:app --reload
```

使用内存仓库做快速测试或演示：

```bash
SEAT_REPOSITORY=memory uvicorn app.main:app --reload
```

后续切换 MySQL 时，只需要替换 `DATABASE_URL`。

业务服务依赖 `app.domain.ports` 中的细粒度仓储协议，运行时由容器装配为 SQLAlchemy 或内存仓储实现。这样服务层不直接依赖具体持久化类，便于测试和后续拆分仓储实现。

后端按职责分层组织：

- `app/api/routes`：接口路由。管理端接口已按 `admin_rooms`、`admin_seats`、`admin_reservations`、`admin_system`、`admin_rbac` 拆分，`admin.py` 只负责聚合注册。
- `app/api/presenters.py`：接口返回对象组装，避免路由层重复拼装响应字段。
- `app/modules`：业务服务层，依赖领域协议，不直接导入基础设施实现。
- `app/domain`：领域模型、常量和仓储协议。
- `app/infrastructure/persistence`：内存/SQLAlchemy 持久化实现、ORM 模型、对象映射和演示数据初始化。SQLAlchemy 实现按认证/RBAC、房间座位、预约签到、通知审计系统参数拆成多个 Operations 类，`sqlalchemy_repository.py` 只负责组合和连接初始化。

环境配置加载规则：

1. 先读取 `.env`
2. 再读取 `.env.{APP_ENV}`
3. 最后由真实环境变量覆盖

示例模板见：

- `../.env.example`
- `../config/env/.env.dev.example`
- `../config/env/.env.test.example`
- `../config/env/.env.prod.example`

## 数据库迁移

安装依赖后，可直接执行 Alembic 迁移：

```bash
cd backend
python3 -m alembic upgrade head
```

查看当前版本：

```bash
cd backend
python3 -m alembic current
```

如果后续切换 MySQL，保持 `DATABASE_URL` 指向目标库，再执行相同命令即可。

开启 APScheduler 后台任务：

```bash
ENABLE_SCHEDULER=1 uvicorn app.main:app --reload
```

后台任务当前每分钟执行一次：

1. 生成预约前提醒和迟到提醒。
2. 自动取消超时未签到预约并生成违约记录。

## 已实现接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | /health | 健康检查 |
| POST | /api/auth/login | 登录 |
| GET | /api/auth/me | 获取当前用户 |
| GET | /api/notifications | 查询站内通知 |
| GET | /api/seats/search | 查询可用座位 |
| POST | /api/reservations | 创建预约 |
| GET | /api/reservations/current | 查询当前预约 |
| GET | /api/reservations/history | 查询预约历史 |
| POST | /api/reservations/{id}/cancel | 取消预约 |
| POST | /api/reservations/{id}/sign-in | 签到 |
| GET | /api/admin/rooms | 查询自习室 |
| POST | /api/admin/rooms | 新增自习室 |
| PUT | /api/admin/rooms/{id} | 更新自习室 |
| GET | /api/admin/seats | 查询座位 |
| POST | /api/admin/seats | 新增座位 |
| PUT | /api/admin/seats/{id} | 更新座位 |
| GET | /api/admin/parameters | 查询系统参数 |
| PUT | /api/admin/parameters/{key} | 更新系统参数 |
| POST | /api/admin/sign-codes | 生成自习室签到码 |
| POST | /api/admin/tasks/auto-cancel | 自动取消未签到预约 |
| POST | /api/admin/tasks/reminders | 生成预约提醒通知 |
| GET | /api/admin/violations | 查询违约记录 |
| GET | /api/admin/rbac/roles | 查询角色权限 |
| PUT | /api/admin/rbac/roles/{role}/permissions | 更新角色权限 |
| PUT | /api/admin/rbac/users/{id}/roles | 更新用户角色 |
| GET | /api/admin/users | 查询用户 |
| POST | /api/admin/users | 创建用户 |
| PUT | /api/admin/users/{id} | 更新用户 |
| GET | /api/admin/audit-logs | 查询审计日志 |
| POST | /api/assistant/chat | 智能助手规则兜底查询 |
| POST | /api/assistant/agent-reserve | Agent 自动预约方案生成/自动下单 |
| POST | /api/assistant/agent-reserve/confirm | 确认 Agent 推荐方案并预约 |

## 当前限制

1. 默认使用 SQLAlchemy + SQLite，也支持通过环境变量切换到内存仓库。
2. 已实现登录、当前用户、自习室/座位/开放规则管理、系统参数、用户管理、RBAC、审计日志、预约、签到、通知和违约记录。
3. 已实现密码哈希、JWT access token、会话过期、数据库唯一约束、SQLite 并发修正，以及接口级权限校验。
4. SQLAlchemy 仓储和 Alembic 初始迁移已落地，后续可继续扩展为 MySQL。
5. APScheduler、智能助手规则兜底和 Agent 自动预约已形成可演示闭环；如需线上化，仍建议继续补刷新机制、监控和更完整的安全测试。
