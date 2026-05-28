# 前端架构详解

**版本**: 1.0.0  
**日期**: 2026-04-21

---

## 目录

1. [技术栈](#1-技术栈)
2. [目录结构](#2-目录结构)
3. [应用启动与整体布局](#3-应用启动与整体布局)
4. [HTTP 与 API 设计](#4-http-与-api-设计)
5. [路由与权限控制](#5-路由与权限控制)
6. [状态管理](#6-状态管理)
7. [页面与组件划分](#7-页面与组件划分)
8. [关键交互流程](#8-关键交互流程)
9. [测试与质量保障](#9-测试与质量保障)

---

## 1. 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue | 3.5+ | 前端框架 |
| TypeScript | 5.x | 类型安全 |
| Vite | 6.x | 构建与开发服务器 |
| Pinia | 2.x | 全局状态管理 |
| Vue Router | 4.x | 路由管理 |
| Element Plus | 2.x | UI 组件库 |
| ECharts | 5.x | 统计图表展示 |
| Vitest | 2.x | 单元测试 |
| Vue Test Utils | 2.x | 组件测试 |

### 1.1 选型原因

- **Vue 3 + Composition API**: 组件逻辑组织更清晰，适合页面和业务组件拆分。
- **TypeScript**: 对接口返回结构、角色权限和表单数据做静态约束。
- **Vite**: 本地启动速度快，适合课程项目持续迭代。
- **Pinia**: 仅维护少量全局状态，学习成本低，和 Vue 3 配合自然。
- **Element Plus**: 表格、表单、弹窗等后台管理场景组件齐全。

---

## 2. 目录结构

当前前端代码位于 `frontend/src`，采用 `app / modules / shared` 的混合式结构：

```text
frontend/src/
├── main.ts                         # 兼容入口，转发到 app/main.ts
├── style.css                       # 全局样式
├── api.ts                          # API 聚合导出
├── router.ts                       # 兼容出口，转发到 app/router
├── navigation.ts                   # 兼容出口，转发到 app/navigation
├── app/
│   ├── main.ts                     # 正式应用入口
│   ├── App.vue                     # 根组件
│   ├── router/
│   │   └── index.ts                # 路由定义与守卫
│   └── navigation/
│       └── index.ts                # 菜单与默认首页规则
├── modules/
│   ├── auth/
│   │   ├── api.ts                  # 认证接口
│   │   ├── store.ts                # 登录态
│   │   └── pages/LoginPage.vue
│   ├── student/
│   │   ├── api.ts                  # 学生端接口
│   │   └── pages/                  # 学生端页面
│   ├── admin/
│   │   ├── api.ts                  # 管理端接口
│   │   └── pages/                  # 管理端页面
│   └── assistant/
│       ├── api.ts                  # 智能助手接口
│       └── components/AssistantWidget.vue
├── shared/
│   ├── api/http.ts                 # 统一请求封装
│   ├── components/                 # 跨模块复用组件
│   ├── composables/                # 通用组合式函数
│   └── types/api.ts                # 通用类型
├── views/                          # 兼容层，逐步迁移中
├── components/                     # 兼容层，逐步迁移中
└── types/                          # 兼容层，逐步迁移中
```

### 2.1 分层原则

- **`app/`**: 应用壳、路由、导航等全局装配层。
- **`modules/`**: 按业务域组织页面、接口和状态，避免学生端/管理端逻辑散落在顶层。
- **`shared/`**: 跨模块复用的请求底座、组件、组合式函数和类型。
- **兼容层**: 原有 `views/`、`components/`、`types/` 仍保留，用于渐进式迁移。

---

## 3. 应用启动与整体布局

### 3.1 启动流程

`main.ts` 负责完成应用初始化：

1. 创建 Vue 应用实例。
2. 注册 Pinia、Router、Element Plus。
3. 批量注册 Element Plus 图标。
4. 在挂载前调用 `useAuthStore(pinia).restore()` 恢复本地登录态。
5. 挂载到 `#app`。

### 3.2 根组件策略

`App.vue` 只有一个职责：根据当前路由和登录状态，决定展示：

- `LoginView` 等公共页面
- `AppShell` 统一业务外壳

这意味着登录页不共享后台导航，而学生端和管理端共用同一套布局壳。

### 3.3 统一应用壳

`components/layout/AppShell.vue` 提供：

- 左侧导航栏
- 顶部面包屑
- 主内容区 `RouterView`
- 移动端导航 `MobileNav`
- 全局助手入口 `AssistantWidget`

布局层同时根据当前角色显示信用分、菜单分组和退出登录按钮，保证学生端和管理端的导航体验一致。

---

## 4. HTTP 与 API 设计

### 4.1 统一请求入口

`api/http.ts` 是所有接口访问的底座，核心职责包括：

- 根据 `VITE_API_BASE_URL` 组装后端地址
- 注入 `Authorization: Bearer <token>`
- 统一拼接 query 参数
- 解析统一响应包裹 `ApiEnvelope<T>`
- 统一转换 401/403/5xx 与网络错误

### 4.2 请求去重机制

前端对同一路径 + 同一查询参数的请求使用 `AbortController` 做自动去重：

- 新请求发起时，取消旧的同类请求
- 避免快速重复点击造成响应覆盖
- 降低座位搜索等高频交互的无效请求数量

这套机制特别适合：

- 座位查询反复筛选
- 管理端列表页频繁切换条件
- 智能助手多次提交同类问题

### 4.3 API 模块拆分

接口按领域拆分为 4 类：

- `auth.ts`: 登录、当前用户信息
- `reservations.ts`: 搜索座位、创建预约、签到、通知、仪表盘
- `admin.ts`: 房间、座位、开放规则、参数、RBAC、用户、审计、违约等管理接口
- `assistant.ts`: 智能问答与 Agent 自动预约

最终通过 `api.ts` 聚合为统一 `api` 对象，页面层只需从一个出口调用接口。

---

## 5. 路由与权限控制

### 5.1 路由组织

路由定义集中在 `router.ts`，按角色划分：

- `/login`
- `/student/*`
- `/admin/*`

每个业务页面都直接映射到一个 `View` 组件，避免过深嵌套路由带来的维护成本。

### 5.2 权限控制方式

路由通过 `meta.roles` 声明访问角色，例如：

- 学生端页面：`['student']`
- 管理端页面：`['admin', 'sysadmin']`
- 系统管理页面：`['sysadmin']`

`beforeEach` 守卫会从 `localStorage` 中读取 `seat-auth`：

1. 未登录用户访问业务页面时跳转 `/login`
2. 已登录用户访问 `/login` 时自动跳转默认首页
3. 角色不匹配时回退到该角色可访问的默认页面

### 5.3 导航配置

`navigation.ts` 定义菜单清单与默认首页规则：

- 学生默认首页：`/student/dashboard`
- 管理员默认首页：`/admin/rooms`

菜单项同时包含 `label / description / roles / section`，布局组件可以直接渲染分组导航，无需在模板中硬编码菜单。

---

## 6. 状态管理

### 6.1 全局状态范围

当前前端只保留一个核心全局 Store：`stores/auth.ts`。

管理字段包括：

- `token`
- `userId`
- `username`
- `realName`
- `roles`
- `permissions`
- `creditScore`

### 6.2 设计原则

- **登录态集中管理**: 登录、退出、恢复都在一个 Store 内完成。
- **最小全局状态**: 查询列表、表单状态保留在页面内，不盲目全局化。
- **持久化明确**: 仅把必要认证信息存到本地。

### 6.3 关键动作

- `restore()`: 页面刷新后恢复登录态
- `login()`: 调用认证接口并跳转默认首页
- `logout()`: 清空状态、移除本地缓存、返回登录页
- `persist()`: 统一管理本地存储写入

---

## 7. 页面与组件划分

### 7.1 学生端页面

学生端主要围绕“查座位、预约、签到、接收提醒、智能交互”展开：

- `StudentDashboardView.vue`: 统计信息与最近状态
- `StudentSeatsView.vue`: 按日期、时段、偏好搜索并预约座位
- `StudentReservationsView.vue`: 当前预约与历史预约
- `StudentNotificationsView.vue`: 站内通知
- `StudentSignInView.vue`: 输入签到码完成签到
- `StudentAssistantView.vue`: 自然语言问答和 Agent 自动预约

### 7.2 管理端页面

管理端围绕“资源管理、规则配置、审计追踪”展开：

- 房间管理
- 座位管理
- 开放规则管理
- 通知记录查看
- 审计日志查看
- 违约记录查看
- 签到码生成
- 系统参数配置
- RBAC 管理
- 用户管理

### 7.3 可复用组件

组件设计遵循“布局组件、业务组件、通用组件”三类拆分：

- **布局组件**: `AppShell`、`MobileNav`
- **通用组件**: `PageHeader`、`FeedbackBanner`
- **业务组件**: `SeatMap`、`StatsDashboard`、`AssistantWidget`

### 7.4 `features/` 目录的作用

`features/admin` 与 `features/student` 下放置纯逻辑模块，例如：

- 表单校验
- 参数目录配置
- 再次预约规则

这样能避免把所有逻辑堆进 Vue 单文件组件中，也能直接编写单元测试。

---

## 8. 关键交互流程

### 8.1 登录流程

```text
登录页提交用户名密码
        ↓
authApi.login()
        ↓
auth store 写入 token / 用户信息 / 角色
        ↓
persist() 保存到 localStorage
        ↓
router.push(getDefaultRoute(roles))
```

### 8.2 座位搜索与预约流程

```text
StudentSeatsView 输入筛选条件
        ↓
reservationApi.searchSeats()
        ↓
后端返回可预约座位列表
        ↓
用户点击“预约该座位”
        ↓
reservationApi.createReservation()
        ↓
页面显示成功提示
```

### 8.3 Agent 自动预约流程

```text
学生输入自然语言需求
        ↓
assistantApi.agentReservePreview()
        ↓
后端解析时间/偏好并生成候选方案
        ↓
需要确认时展示推荐座位与候选列表
        ↓
assistantApi.agentReserveConfirm()
        ↓
返回预约结果并展示预约编号
```

---

## 9. 测试与质量保障

前端测试当前覆盖两类内容：

- **纯逻辑测试**: `features/admin/*.test.ts`、`features/student/*.test.ts`
- **页面/路由测试**: `navigation.test.ts`、`StudentAssistantView.test.ts`

### 9.1 测试重点

- 导航与默认首页规则
- 管理端参数和表单校验逻辑
- 学生端再次预约逻辑
- 智能助手页面的基本渲染与交互

### 9.2 质量约束

- TypeScript 类型约束接口数据结构
- 路由守卫保证页面访问边界
- 统一 HTTP 封装减少重复错误处理
- 页面内统一使用消息提示反馈异常

---

**上一篇**: [后端架构详解](02-backend-architecture.md)  
**下一篇**: [数据库设计](04-database-design.md)
