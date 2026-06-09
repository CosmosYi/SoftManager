# 自习座位预约系统前端

前端基于 `Vue 3 + TypeScript + Vite`，覆盖学生端、管理端和系统管理端页面。

## 目录结构

```text
frontend/
├── src/
│   ├── app/            # 应用入口、根组件、路由与导航
│   ├── modules/        # auth / student / admin / assistant 业务模块
│   ├── shared/         # HTTP 底座、共享组件、组合函数和类型
│   └── features/       # 可单测的纯业务逻辑
├── package.json
└── vite.config.ts
```

业务页面放在 `modules/*/pages`，跨模块组件和工具放在 `shared/`，纯业务规则放在 `features/`。

## 运行方式

```bash
cd frontend
npm install
npm run dev
```

测试与构建：

```bash
npm test
npm run build
```

默认开发地址：

```text
http://localhost:5173
```

如果后端不是默认端口，可通过根目录环境变量配置：

- `VITE_API_BASE_URL`

## 当前页面范围

学生端：

- 登录
- 首页仪表盘
- 座位查询与预约
- 当前预约与历史记录
- 通知中心
- 签到
- 智能助手 / Agent 自动预约

管理端：

- 自习室管理
- 座位管理
- 开放规则
- 通知记录
- 审计日志
- 违约记录
- 签到码生成
- 系统参数
- RBAC
- 用户管理

## 相关文档

- [当前代码架构说明](../docs/CURRENT_CODE_ARCHITECTURE.md)
- [代码架构详细讲解](../docs/reviews/代码架构详细讲解.md)
