# 自习座位预约系统

<div align="center">

**软件过程管理 26-30 组课程项目**

[![Tests](https://img.shields.io/badge/tests-121%20backend%20%2B%2033%20frontend-brightgreen)](backend/tests)
[![Coverage](https://img.shields.io/badge/coverage-70%25+-brightgreen)](backend/tests)
[![Python](https://img.shields.io/badge/python-3.11+-blue)](backend)
[![Vue](https://img.shields.io/badge/vue-3.5+-brightgreen)](frontend)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

一个功能完整的自习座位预约管理系统，支持学生预约、签到、管理员管理、RBAC 权限控制、智能助手等功能。

[功能特性](#功能特性) • [快速开始](#快速开始) • [技术栈](#技术栈) • [文档](#文档) • [演示](#演示)

</div>

---

## 📋 目录

- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [配置说明](#配置说明)
- [测试](#测试)
- [部署](#部署)
- [文档](#文档)
- [演示账号](#演示账号)

---

## ✨ 功能特性

### 学生端功能

- 🔍 **座位搜索**：按时间段、座位属性（电源、窗户）搜索可用座位
- 📅 **座位预约**：预约指定时间段的座位，支持最长 4 小时
- ✅ **签到功能**：使用签到码完成签到，防止爽约
- 📜 **预约历史**：查看历史预约记录，支持再次预约
- 🔔 **通知提醒**：预约前 15 分钟提醒、迟到提醒
- 🤖 **智能助手**：自然语言交互，智能推荐座位
- 🎯 **Agent 自动预约**：AI 自动解析需求并完成预约

### 管理端功能

- 🏢 **自习室管理**：创建、编辑、停用自习室，配置开放时间
- 💺 **座位管理**：批量创建座位，配置座位属性
- ⚠️ **违约记录**：查看学生违约情况（未签到、迟到等）
- 📢 **通知管理**：查看和管理系统通知
- 📊 **审计日志**：记录所有管理员操作，可追溯

### 系统管理功能

- 👥 **用户管理**：创建、编辑用户，分配角色
- 🔐 **RBAC 权限**：基于角色的访问控制，细粒度权限管理
- ⚙️ **系统参数**：配置预约时长、签到超时等参数

### 自动化功能

- ⏰ **定时提醒**：预约前 15 分钟自动提醒
- 🚨 **迟到提醒**：预约后 10 分钟未签到提醒
- ❌ **自动取消**：预约后 15 分钟未签到自动取消并记录违约
- 📝 **违约记录**：自动生成违约记录

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                         前端层 (Vue 3)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  学生端页面   │  │  管理端页面   │  │  系统管理页面 │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            ↓ HTTP/REST API
┌─────────────────────────────────────────────────────────────┐
│                      后端层 (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │     API 路由层 (按认证/预约/管理端子域拆分)             │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  服务层 (ReservationService, AdminService, etc.)     │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │     仓储层 (领域协议 + SQLAlchemy/内存实现)             │   │
│  │  ┌──────────────────┐  ┌──────────────────┐         │   │
│  │  │ InMemoryRepository│  │SQLAlchemyRepository│        │   │
│  │  └──────────────────┘  └──────────────────┘         │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  定时任务 (APScheduler)  │  智能助手 (LLM)           │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      数据层                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ MySQL/SQLite │  │     Redis     │  │  LLM API     │      │
│  │   (持久化)    │  │  (缓存/锁)    │  │  (智能助手)   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

---

## 🛠️ 技术栈

### 前端

- **框架**：Vue 3.5 + TypeScript
- **构建工具**：Vite 6
- **状态管理**：Pinia
- **路由**：Vue Router 4
- **UI 组件**：Element Plus
- **图表**：ECharts
- **测试**：Vitest + Vue Test Utils

### 后端

- **框架**：FastAPI 0.115
- **ORM**：SQLAlchemy 2.0
- **数据库迁移**：Alembic
- **定时任务**：APScheduler
- **缓存**：Redis
- **认证**：JWT + PBKDF2 密码哈希
- **测试**：pytest + pytest-asyncio

### 数据库

- **开发环境**：SQLite
- **生产环境**：MySQL 8.0

### DevOps

- **CI/CD**：DevCloud / GitHub Actions
- **容器化**：Docker + Docker Compose
- **部署策略**：蓝绿部署

---

## 🚀 快速开始

### 前置要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0+（生产环境）
- Redis（可选，用于缓存和分布式锁）

### 1. 克隆仓库

```bash
git clone <repository-url>
cd 软件过程管理
```

### 2. 安装依赖

```bash
# 安装后端依赖
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install
```

### 3. 配置环境

```bash
# 复制环境配置模板
cp .env.example .env

# 编辑配置文件
vim .env
```

主要配置项：
- `DATABASE_URL`：数据库连接字符串
- `JWT_SECRET`：JWT 密钥（生产环境必须修改）
- `REDIS_URL`：Redis 连接字符串（可选）

### 4. 初始化数据库

```bash
cd backend

# 执行数据库迁移
alembic upgrade head

# 生成演示数据（可选）
python ../scripts/seed_demo_data.py
```

### 5. 启动服务

```bash
# 启动后端（终端 1）
cd backend
uvicorn app.main:app --reload --port 8001

# 启动前端（终端 2）
cd frontend
npm run dev
```

### 6. 访问系统

- **前端**：http://localhost:5173
- **后端 API**：http://localhost:8001
- **API 文档**：http://localhost:8001/docs
- **健康检查**：http://localhost:8001/health

---

## 📁 项目结构

```
.
├── backend/                # 后端代码
│   ├── app/
│   │   ├── core/          # 应用装配、配置、容器、时钟
│   │   ├── api/           # 路由、Schema、Presenter、异常处理
│   │   ├── domain/        # 领域模型和常量
│   │   ├── modules/       # auth/reservation/admin/signin 等业务服务
│   │   └── infrastructure/ # 持久化、缓存、锁、监控、调度、安全
│   ├── tests/             # 测试代码
│   ├── alembic/           # 数据库迁移
│   └── requirements.txt   # Python 依赖
│
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── app/          # 应用入口、根组件、路由、导航
│   │   ├── modules/      # auth/student/admin/assistant 业务模块
│   │   ├── shared/       # 共享 API、组件、组合函数和类型
│   │   └── features/     # 可单测的纯业务逻辑
│   ├── src/**/*.test.ts  # 前端单元测试
│   └── package.json      # Node 依赖
│
├── docs/                 # 文档
│   ├── CURRENT_CODE_ARCHITECTURE.md  # 当前代码架构说明
│   ├── API_REFERENCE.md              # API 参考文档
│   ├── design/                       # 项目设计文档
│   ├── requirements/                 # 课程要求
│   └── reviews/                      # 代码讲解与答辩材料
│
├── scripts/              # 脚本
│   ├── seed_demo_data.py  # 演示数据生成
│   ├── backup.sh          # MySQL 数据库备份
│   ├── restore.sh         # MySQL 数据库恢复
│   ├── dev/               # 本地开发启动脚本
│   └── ops/               # 运维检查脚本
│
├── deploy/               # 部署配置
│   ├── docker-compose.yml  # 开发环境
│   ├── docker-compose.prod.yml  # 生产环境
│   └── mysql/            # MySQL 配置
│
├── config/               # 配置文件
│   └── env/              # 环境配置模板
│
└── README.md             # 本文件
```

---

## ⚙️ 配置说明

### 环境变量

系统支持分层配置，按以下顺序读取：

1. `.env` - 基础配置
2. `.env.{APP_ENV}` - 环境特定配置（dev/test/prod）
3. 环境变量 - 最高优先级

主要配置项：

```bash
# 应用环境
APP_ENV=dev  # dev/test/prod

# 数据库
DATABASE_URL=mysql://user:pass@localhost:3306/seat_reservation?charset=utf8mb4

# 仓储模式
SEAT_REPOSITORY=sqlalchemy  # memory/sqlalchemy

# JWT 认证
JWT_SECRET=your-secret-key-here
SESSION_TTL_MINUTES=1440

# 定时任务
ENABLE_SCHEDULER=1  # 1=启用，0=禁用

# Redis（可选）
REDIS_URL=redis://localhost:6379/0

# 日志
LOG_LEVEL=INFO
LOG_FILE=/var/log/seat_reservation/app.log
LOG_JSON=1
```

### LLM 配置

智能助手支持 OpenAI 兼容的大模型 API：

```yaml
# config/llm.yaml
intent_provider:
  type: openai_compatible
  base_url: https://api.openai.com/v1
  api_key: your-api-key
  model: gpt-4
  temperature: 0.7
  max_tokens: 500
```

---

## 🧪 测试

### 运行所有测试

```bash
# 后端测试
cd backend
pytest tests/ -v

# 前端测试
cd frontend
npm test

# 测试覆盖率
cd backend
pytest tests/ --cov=app --cov-report=html
```

### 测试统计

- **后端**：121 个测试通过，7 个跳过
- **前端**：33 个测试通过
- **覆盖率**：> 70%

测试类型：
- ✅ 单元测试
- ✅ 集成测试
- ✅ API 测试
- ✅ 并发测试
- ✅ 安全测试
- ✅ 权限测试

---

## 🚢 部署

### Docker Compose 部署

```bash
# 开发环境
docker-compose up -d

# 生产环境
docker-compose -f deploy/docker-compose.prod.yml up -d
```

### 健康检查

```bash
# 检查后端服务
curl http://localhost:8001/health

# 检查数据库连接
curl http://localhost:8001/api/auth/login -X POST \
  -H "Content-Type: application/json" \
  -d '{"username":"student001","password":"pass123"}'
```

---

## 📚 文档

- [当前代码架构说明](docs/CURRENT_CODE_ARCHITECTURE.md)
- [代码架构详细讲解](docs/reviews/代码架构详细讲解.md)
- [API 参考文档](docs/API_REFERENCE.md)
- [项目设计文档](docs/design/自习座位预约系统项目设计文档.md)
- [课程要求](docs/requirements/26春软件过程管理lab.md)
- [在线 API 文档](http://localhost:8001/docs) - 启动后端后访问 Swagger UI

---

## 👤 演示账号

系统提供以下演示账号（运行 `seed_demo_data.py` 后可用）：

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 学生 | student001 | pass123 | 普通学生账号 |
| 学生 | student002 | pass123 | 不同院系学生 |
| 管理员 | admin001 | admin123 | 自习室管理员 |
| 系统管理员 | sysadmin | admin123 | 拥有所有权限 |

---

## 📊 项目统计

- **代码行数**：~23,000 行
- **提交次数**：100+
- **测试用例**：105 个
- **文档页数**：50+
- **开发周期**：12 周

---

## 🤝 贡献

本项目为课程项目，由 26-30 组成员共同开发。

---

## 📄 许可证

MIT License

---

## 📞 联系方式

- **项目组**：26-30 组
- **邮箱**：support@example.com

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给我们一个 Star！**

Made with ❤️ by 26-30 组

</div>
