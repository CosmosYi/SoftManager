# MySQL 生产环境配置指南

## 概述

本文档说明如何将自习座位预约系统从 SQLite 开发环境切换到 MySQL 生产环境。

## 前置要求

- MySQL 5.7+ 或 MySQL 8.0+
- Python 3.11+
- 已安装 `mysqlclient` 或 `pymysql` 驱动

## 一、安装 MySQL 驱动

### 方案1：mysqlclient（推荐，性能更好）

```bash
# Ubuntu/Debian
sudo apt-get install python3-dev default-libmysqlclient-dev build-essential
pip install mysqlclient

# macOS
brew install mysql
pip install mysqlclient

# CentOS/RHEL
sudo yum install python3-devel mysql-devel
pip install mysqlclient
```

### 方案2：PyMySQL（纯 Python 实现，兼容性好）

```bash
pip install pymysql
```

如果使用 PyMySQL，需要在应用启动前添加：

```python
import pymysql
pymysql.install_as_MySQLdb()
```

## 二、创建 MySQL 数据库

### 1. 登录 MySQL

```bash
mysql -u root -p
```

### 2. 创建数据库和用户

```sql
-- 创建数据库（使用 utf8mb4 字符集）
CREATE DATABASE seat_reservation CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建专用用户
CREATE USER 'seat_app'@'localhost' IDENTIFIED BY 'your_secure_password_here';

-- 授予权限
GRANT ALL PRIVILEGES ON seat_reservation.* TO 'seat_app'@'localhost';

-- 如果需要远程访问
CREATE USER 'seat_app'@'%' IDENTIFIED BY 'your_secure_password_here';
GRANT ALL PRIVILEGES ON seat_reservation.* TO 'seat_app'@'%';

-- 刷新权限
FLUSH PRIVILEGES;
```

### 3. 验证数据库创建

```sql
SHOW DATABASES;
USE seat_reservation;
SHOW TABLES;
```

## 三、配置应用连接

### 1. 更新环境变量

创建或编辑 `config/env/.env.prod` 文件：

```bash
# 应用环境
APP_ENV=prod

# 数据库配置
DATABASE_URL=mysql://seat_app:your_secure_password_here@localhost:3306/seat_reservation?charset=utf8mb4

# 仓库模式（必须使用 sqlalchemy）
SEAT_REPOSITORY=sqlalchemy

# JWT 密钥（必须修改为安全的随机字符串）
JWT_SECRET=your_production_jwt_secret_here

# 会话过期时间（分钟）
SESSION_TTL_MINUTES=1440

# 定时任务（生产环境建议启用）
ENABLE_SCHEDULER=1

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=/var/log/seat_reservation/app.log
LOG_JSON=1

# Redis 配置（可选，用于缓存和分布式锁）
REDIS_URL=redis://localhost:6379/0
```

### 2. 生成安全的 JWT 密钥

```bash
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

将生成的密钥替换 `JWT_SECRET` 的值。

### 3. 数据库 URL 格式说明

```
mysql://用户名:密码@主机:端口/数据库名?charset=utf8mb4
```

示例：
- 本地数据库：`mysql://seat_app:password@localhost:3306/seat_reservation?charset=utf8mb4`
- 远程数据库：`mysql://seat_app:password@192.168.1.100:3306/seat_reservation?charset=utf8mb4`
- 使用 PyMySQL：`mysql+pymysql://seat_app:password@localhost:3306/seat_reservation?charset=utf8mb4`

## 四、数据库迁移

### 1. 运行 Alembic 迁移

```bash
cd backend

# 检查当前迁移状态
alembic current

# 查看待执行的迁移
alembic history

# 执行迁移到最新版本
alembic upgrade head
```

### 2. 验证表结构

```bash
mysql -u seat_app -p seat_reservation

# 查看所有表
SHOW TABLES;

# 查看表结构示例
DESC users;
DESC study_rooms;
DESC reservations;
```

预期表列表：
- `alembic_version` - 迁移版本记录
- `users` - 用户表
- `study_rooms` - 自习室表
- `seats` - 座位表
- `opening_rules` - 开放时间规则表
- `reservations` - 预约表
- `reservation_slots` - 预约时间段表
- `room_sign_codes` - 签到码表
- `violation_records` - 违约记录表
- `notifications` - 通知表
- `audit_logs` - 审计日志表
- `sessions` - 会话表
- `role_permissions` - 角色权限表
- `system_parameters` - 系统参数表

### 3. 初始化数据

```bash
# 运行演示数据脚本
cd scripts
python seed_demo_data.py
```

## 五、性能优化

### 1. 添加索引

系统已在模型中定义了基本索引，但可以根据实际查询模式添加额外索引：

```sql
-- 预约查询优化
CREATE INDEX idx_reservations_student_status ON reservations(student_id, status);
CREATE INDEX idx_reservations_seat_time ON reservations(seat_id, start_at, end_at);

-- 座位查询优化
CREATE INDEX idx_seats_room_status ON seats(room_id, status);

-- 通知查询优化
CREATE INDEX idx_notifications_receiver_created ON notifications(receiver_id, created_at);

-- 审计日志查询优化
CREATE INDEX idx_audit_logs_actor_created ON audit_logs(actor_id, created_at);
```

### 2. MySQL 配置优化

编辑 MySQL 配置文件（`/etc/mysql/my.cnf` 或 `/etc/my.cnf`）：

```ini
[mysqld]
# 连接数配置
max_connections = 200
max_connect_errors = 100

# InnoDB 配置
innodb_buffer_pool_size = 1G
innodb_log_file_size = 256M
innodb_flush_log_at_trx_commit = 2
innodb_flush_method = O_DIRECT

# 查询缓存（MySQL 5.7）
query_cache_type = 1
query_cache_size = 64M

# 字符集
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci

# 慢查询日志
slow_query_log = 1
slow_query_log_file = /var/log/mysql/slow.log
long_query_time = 2
```

重启 MySQL：

```bash
sudo systemctl restart mysql
```

### 3. 连接池配置

系统已在 `backend/app/database.py` 中配置了连接池：

```python
engine_kwargs.update({
    "pool_size": 20,          # 连接池大小
    "max_overflow": 10,       # 最大溢出连接数
    "pool_pre_ping": True,    # 连接前检查
    "pool_recycle": 3600,     # 连接回收时间（秒）
})
```

可根据实际负载调整这些参数。

## 六、备份策略

### 1. 自动备份脚本

创建 `scripts/backup_mysql.sh`：

```bash
#!/bin/bash

# 配置
DB_USER="seat_app"
DB_PASS="your_password"
DB_NAME="seat_reservation"
BACKUP_DIR="/var/backups/mysql"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/seat_reservation_$DATE.sql.gz"

# 创建备份目录
mkdir -p $BACKUP_DIR

# 执行备份
mysqldump -u $DB_USER -p$DB_PASS \
  --single-transaction \
  --routines \
  --triggers \
  --events \
  $DB_NAME | gzip > $BACKUP_FILE

# 删除7天前的备份
find $BACKUP_DIR -name "seat_reservation_*.sql.gz" -mtime +7 -delete

echo "备份完成: $BACKUP_FILE"
```

### 2. 设置定时备份

```bash
# 添加到 crontab
crontab -e

# 每天凌晨2点执行备份
0 2 * * * /path/to/scripts/backup_mysql.sh >> /var/log/mysql_backup.log 2>&1
```

### 3. 恢复数据

```bash
# 解压并恢复
gunzip < /var/backups/mysql/seat_reservation_20260419_020000.sql.gz | \
  mysql -u seat_app -p seat_reservation
```

## 七、监控和维护

### 1. 监控连接数

```sql
-- 查看当前连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看最大连接数
SHOW VARIABLES LIKE 'max_connections';

-- 查看当前活动连接
SHOW PROCESSLIST;
```

### 2. 监控慢查询

```bash
# 查看慢查询日志
tail -f /var/log/mysql/slow.log

# 分析慢查询
mysqldumpslow -s t -t 10 /var/log/mysql/slow.log
```

### 3. 表维护

```sql
-- 分析表
ANALYZE TABLE reservations;

-- 优化表
OPTIMIZE TABLE reservations;

-- 检查表
CHECK TABLE reservations;
```

## 八、Docker Compose 配置

更新 `deploy/docker-compose.yml` 添加 MySQL 服务：

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: root_password
      MYSQL_DATABASE: seat_reservation
      MYSQL_USER: seat_app
      MYSQL_PASSWORD: your_password
    ports - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
      - ./mysql/conf.d:/etc/mysql/conf.d
    command: --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ../backend
      dockerfile: Dockerfile
    environment:
      APP_ENV: prod
      DATABASE_URL: mysql://seat_app:your_password@mysql:3306/seat_reservation?charset=utf8mb4
      SEAT_REPOSITORY: sqlalchemy
      ENABLE_SCHEDULER: "1"
      JWT_SECRET: ${JWT_SECRET}
      REDIS_URL: redis://dis:6379/0
    ports:
      - "8001:8001"
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_started

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  frontend:
    build:
      context: ..
      dockerfile: frontend/Dockerfile
    ports:
      - "8080:80"
    depends_on:
      - backend

volumes:
  mysql_data:
  redis_data:
```

## 九、部署检查清单

部署到生产环境前，请确认以下事项：

- [ ] MySQL 数据库已创建并配置正确的字符集
- [ ] 数据库用户已创建并授- [ ] `.env.prod` 文件已配置正确的数据库连接字符串
- [ ] JWT_SECRET 已设置为安全的随机字符串（不是默认值）
- [ ] Alembic 迁移已成功执行
- [ ] 初始数据已导入（用户、角色权限等）
- [ ] 数据库索引已创建
- [ ] 备份脚本已配置并测试
- [ ] 监控和日志已配置
- [ ] 连接池参数已根据负载调整
- [ ] 防火墙规则已配置（如果需要远程访问）

## 十、常见问题

### Q1: 连接被拒绝

**错误**: `Can't connect to MySQL server on 'localhost'`

**解决方案**:
1. 检查 MySQL 服务是否运行：`sudo systemctl status mysql`
2. 检查端口是否正确：`netstat -tlnp | grep 3306`
3. 检查防火墙规则：`sudo ufw status`

### Q2: 认证失败

**错误**: `Access denied for user 'seat_app'@'localhost'`

**解决方案**:
1. 验证用户名和密码是否正确
2. 检查用户权限：`SHOW GRANTS FOR 'seat_app'@'localhost';`
3. 如果使用 MySQL 8.0，可能需要修改认证插件：
   ```sqlUSER 'seat_app'@'localhost' IDENTIFIED WITH mysql_native_password BY 'password';
   ```

### Q3: 字符集问题

**错误**: 中文显示乱码

**解决方案**:
1. 确认数据库字符集：`SHOW VARIABLES LIKE 'character%';`
2. 确认连接字符集：在 DATABASE_URL 中添加 `?charset=utf8mb4`
3. 重新创建数据库时指定字符集

### Q4: 迁移失败

**错误**: `alembic.util.exc.CommandError: Can't locate revision identified by 'xxx'`

**解决方案**:
1. 检查 alembic_version 表：`SELECT * FROM alembic_version;`
2. 如果表为空或版本不匹配，手动设置：
   ```sql
   DELETE FROM alembic_version;
   INSERT INTO alembic_version VALUES ('revision_id');
   ```
3. 或者删除所有表，重新运行迁移

### Q5: 性能问题

**症状**: 查询缓慢，响应时间长

**解决方案**:
1. 启用慢查询日志，分析慢查询
2. 使用 EXPLAIN 分析查询计划
3. 添加适当的索引
4. 调整连接池大小
5. 优化 MySQL 配置参数

## 十一、从 SQLite 迁移数据

如果需要将现有 SQLite 数据迁移到 MySQL：

### 方法1：使用脚本导出导入

```python
# scripts/migrate_sqlite_to_mysql.py
import sys
from pathlib import Path

backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository

# 源数据库（SQLite）
source_repo = create_sqlalchemy_repository("sqlite:///./seat_reservation.db")

# 目标数据库（MySQL）
target_repo = create_sqlalchemy_repository(
    "mysql://seat_app:password@localhost:3306/seat_reservation?charset=utf8mb4"
)

# 迁移用户
for user in source_repo.list_users():
    try:
        target_repo.create_user(
            username=user.username,
            password=user.password,
            department_id=user.department_id,
            roles=list(user.roles),
            real_name=user.real_name,
            user_type=user.user_type,
            status=user.status,
        )
        print(f"✅ 迁移用户: {user.username}")
    except Exception as e:
        print(f"❌ 迁移用户失败 {user.username}: {e}")

# 迁移自习室约等...
print("迁移完成！")
```

### 方法2：使用 mysqldump 和 sqlite3

```bash
# 导出 SQLite 数据
sqlite3 seat_reservation.db .dump > data.sql

# 转换 SQL 语法（SQLite -> MySQL）
# 需要手动调整一些语法差异

# 导入到 MySQL
mysql -u seat_app -p seat_reservation < data.sql
```

## 总结

完成以上配置后，系统将使用 MySQL 作为生产数据库，具备更好的性能、并发能力和数据安全性。

如有问题，请参考：
- MySQL 官方文档：https://dev.mysql.com/doc/
- SQLAlchemy 文档：https://docs.sqlalchemy.org/
- Alembic 文档：https://alembic.sqlalchemy.org/
