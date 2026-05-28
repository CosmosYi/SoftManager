# 自习座位预约系统前端

前端基于 `Vue 3 + TypeScript + Vite`，覆盖学生端、管理端和系统管理端页面。

## 目录结构

```text
frontend/
├── src/
│   ├── api/            # HTTP 封装与接口模块
│   ├── components/     # 布局、通用组件、业务组件
│   ├── features/       # 可单测的纯业务逻辑
│   ├── stores/         # Pinia 状态管理
│   ├── views/          # 页面组件
│   ├── types/          # TypeScript 类型
│   ├── App.vue         # 根组件
│   ├── main.ts         # 入口文件
│   ├── navigation.ts   # 导航配置
│   └── router.ts       # 路由与守卫
├── package.json
└── vite.config.ts
```

## 运行方式

```bash
cd frontend
npm install
npm run dev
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

- [总技术架构文档](../docs/TECHNICAL_ARCHITECTURE.md)
- [前端架构详解](../docs/architecture/03-frontend-architecture.md)
