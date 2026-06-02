# 监控与告警说明

## 1. 目标

监控体系用于回答三个问题：

1. 服务是否还活着。
2. 接口是否变慢或出现大量错误。
3. 预约、签到、违约、缓存等关键业务指标是否异常。

当前项目已具备基础可观测能力：健康检查、结构化日志、Prometheus 指标、Prometheus/Grafana 部署配置和告警规则。

## 2. 可用入口

| 类型 | 地址或文件 | 说明 |
| --- | --- | --- |
| 健康检查 | `GET /health` | 后端基础存活检查 |
| 指标端点 | `GET /metrics` | Prometheus 文本格式指标 |
| 缓存状态 | `GET /metrics/cache/stats` | Redis 缓存统计，Redis 未配置时返回禁用状态 |
| 请求日志 | `backend/app/core/app_factory.py` | 记录方法、路径、状态码、耗时和用户 ID |
| 业务指标 | `backend/app/infrastructure/monitoring/metrics.py` | 预约、取消、签到、违约、请求耗时等指标 |
| 部署配置 | `deploy/docker-compose.monitoring.yml` | Prometheus + Grafana |
| 告警规则 | `deploy/monitoring/alerts.yml` | 错误率、延迟、服务不可用、违约率等 |

## 3. 本地启动监控

先启动后端服务：

```powershell
$env:PYTHONPATH = (Resolve-Path .\backend).Path
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

检查健康状态：

```powershell
Invoke-WebRequest http://127.0.0.1:8002/health
```

检查 Prometheus 指标：

```powershell
Invoke-WebRequest http://127.0.0.1:8002/metrics
```

如需使用 Prometheus 和 Grafana：

```powershell
docker compose -f deploy\docker-compose.monitoring.yml up -d
```

默认入口：

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## 4. 核心指标

| 指标类别 | 观察点 | 异常含义 |
| --- | --- | --- |
| 请求量 | HTTP 请求总数、活跃请求数 | 流量异常或接口被重复调用 |
| 错误率 | 4xx/5xx 状态码 | 登录、权限、业务校验或服务错误 |
| 延迟 | 请求耗时直方图，重点看 P95 | 数据库慢查询、外部服务慢或资源不足 |
| 预约 | 创建预约总数、取消预约总数 | 使用量变化或冲突/取消异常 |
| 签到 | 签到成功/失败次数 | 签到码错误、时间窗口配置异常 |
| 违约 | 违约记录数 | 未签到集中出现或自动取消参数异常 |
| 缓存 | 命中率、连接状态 | Redis 未启动或缓存策略失效 |

## 5. 告警规则

`deploy/monitoring/alerts.yml` 已包含以下规则：

| 告警 | 触发条件 | 处理建议 |
| --- | --- | --- |
| HighErrorRate | 5xx 错误率超过阈值 | 查看最近部署、后端日志和数据库连接 |
| HighLatency | P95 延迟超过阈值 | 检查慢查询、CPU/内存、Redis 状态 |
| ServiceDown | Prometheus 无法抓取后端 | 检查 uvicorn、容器、端口和健康检查 |
| HighViolationRate | 单位时间违约过多 | 检查签到码、签到窗口、自动取消参数 |
| LowCacheHitRate | 缓存命中率过低 | 检查 Redis 连接和缓存键失效策略 |
| TooManyActiveRequests | 活跃请求过高 | 检查前端重复请求、限流和异常流量 |

如果需要邮件、钉钉或企业微信通知，可在 `deploy/docker-compose.monitoring.yml` 中接入 Alertmanager，并在 Prometheus 配置中打开 `alerting` 配置块。

## 6. 日志排查路径

### 6.1 登录或权限异常

1. 查看前端控制台请求状态码。
2. 后端日志中搜索 `POST /api/auth/login` 或目标接口路径。
3. 401 通常表示未登录或 token 失效。
4. 403 通常表示角色缺少权限。
5. 检查 RBAC 页面中的角色权限配置。

### 6.2 预约创建失败

1. 检查返回消息是否为过去时间、超过最大时长、座位不可用或时间冲突。
2. 查看 `reservation_created` 和 `reservation_conflict` 相关日志。
3. 如果使用 SQLAlchemy，检查数据库迁移和唯一约束是否存在。
4. 如果 Redis 未配置，确认本地演示不依赖分布式锁。

### 6.3 自动取消和违约异常

1. 检查 `ENABLE_SCHEDULER` 是否开启。
2. 检查系统参数中的 `auto_cancel_minutes`。
3. 手动调用管理端“执行扫描”验证业务逻辑。
4. 查看 `violation` 日志和 `VIOLATION_RECORDED` 指标。

### 6.4 指标没有数据

1. 确认请求访问的是后端实际端口。
2. 访问 `/metrics`，确认指标端点有内容。
3. 检查 Prometheus `targets` 页面是否为 UP。
4. 检查 `deploy/monitoring/prometheus.yml` 中的后端地址。

## 7. Review 演示建议

演示监控时建议展示以下内容：

1. 打开 `/health`，说明健康检查用于部署和流水线验收。
2. 打开 `/metrics`，展示请求、预约、签到、违约相关指标。
3. 展示 `deploy/monitoring/alerts.yml`，说明已配置错误率、延迟和服务不可用告警。
4. 展示一次预约或签到操作后，说明指标会随业务动作增长。
5. 说明 Redis 未配置时系统可降级运行，但生产环境建议开启 Redis。

## 8. 后续增强

1. 接入 Alertmanager，将告警发送到邮件或群机器人。
2. 增加定时任务最近执行时间和失败次数指标。
3. 增加数据库连接池、慢查询和 Alembic 版本指标。
4. 增加前端异常上报，覆盖浏览器端网络错误和页面异常。
5. 为 Grafana 增加课程演示专用看板，展示预约率、签到率和违约率。
