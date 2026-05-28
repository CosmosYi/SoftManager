# 监控系统部署指南

## 快速启动

### 1. 启动监控服务

```bash
# 确保主服务网络已创建
docker network create seat-network

# 启动 Prometheus + Grafana
cd deploy
docker-compose -f docker-compose.monitoring.yml up -d
```

### 2. 访问监控面板

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000
  - 默认用户名: `admin`
  - 默认密码: `admin123`

### 3. 查看指标

后端应用暴露的指标端点: http://localhost:8000/metrics

## 监控指标说明

### HTTP 请求指标

- `http_requests_total`: 请求总数（按 method, endpoint, status 分类）
- `http_request_duration_seconds`: 请求延迟直方图
- `http_requests_active`: 当前活跃请求数

### 业务指标

- `reservation_created_total`: 预约创建总数
- `reservation_cancelled_total`: 预约取消总数（按原因分类）
- `sign_in_success_total`: 签到成功总数
- `sign_in_failed_total`: 签到失败总数（按原因分类）
- `violation_recorded_total`: 违约记录总数（按类型分类）

### 缓存指标

- `cache_hits_total`: 缓存命中总数
- `cache_misses_total`: 缓存未命中总数

## 告警规则

系统配置了以下告警规则（见 `monitoring/alerts.yml`）：

1. **高错误率告警**: 5xx 错误率超过 5%
2. **高延迟告警**: P95 延迟超过 2 秒
3. **服务不可用告警**: 后端服务停止响应
4. **高违约率告警**: 每小时违约记录超过 10 次
5. **缓存命中率低告警**: 缓存命中率低于 50%
6. **活跃请求数过高告警**: 活跃请求数超过 100

## Grafana 仪表盘

系统预配置了座位预约监控面板，包含以下图表：

1. 请求 QPS
2. 请求延迟 (P95)
3. 错误率
4. 活跃请求数
5. 预约创建速率
6. 预约取消速率
7. 签到成功率
8. 违约记录速率
9. 缓存命中率

## 集成 Alertmanager（可选）

如需配置告警通知（邮件、Slack、钉钉等），可以集成 Alertmanager：

```yaml
# 在 docker-compose.monitoring.yml 中添加
alertmanager:
  image: prom/alertmanager:latest
  ports:
    - "9093:9093"
  volumes:
    - ./monitoring/alertmanager.yml:/etc/alertmanager/alertmanager.yml
```

## 生产环境建议

1. **数据持久化**: 确保 Prometheus 和 Grafana 数据卷已正确配置
2. **告警通知**: 配置 Alertmanager 发送告警到运维团队
3. **数据保留**: 根据需求调整 Prometheus 数据保留时间
4. **访问控制**: 修改 Grafana 默认密码，配置 HTTPS
5. **资源限制**: 为监控服务配置合理的 CPU 和内存限制
