# 部署目录

当前目录已提供基础部署入口：

- `docker-compose.yml`：本地容器化启动入口
- `nginx.conf`：前端静态资源与 `/api` 代理配置

当前部署方案基于 SQLite 持久化，后续切 MySQL 时补充数据库服务和驱动即可。
