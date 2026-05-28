# 备份与恢复方案

## 自动备份

### 1. 配置定时备份

使用 cron 配置每日自动备份：

```bash
# 编辑 crontab
crontab -e

# 添加以下行（每天凌晨 2 点执行备份）
0 2 * * * /path/to/scripts/backup.sh >> /var/log/seat-reservation-backup.log 2>&1
```

### 2. 环境变量配置

在执行备份前设置以下环境变量：

```bash
export DB_NAME=seat_reservation
export DB_USER=root
export DB_PASSWORD=your_password
export DB_HOST=localhost
export DB_PORT=3306

# 可选: S3 备份
export S3_BUCKET=your-backup-bucket
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
```

### 3. Docker 环境备份

在 Docker 环境中执行备份：

```bash
# 进入数据库容器执行备份
docker exec seat-mysql /bin/bash -c "mysqldump -u root -p\$MYSQL_ROOT_PASSWORD seat_reservation | gzip > /backup/backup_$(date +%Y%m%d_%H%M%S).sql.gz"

# 或使用备份脚本
docker exec -e DB_PASSWORD=your_password seat-mysql /scripts/backup.sh
```

## 数据恢复

### 1. 查看可用备份

```bash
ls -lh /var/backups/seat-reservation/
```

### 2. 恢复数据库

```bash
# 恢复指定备份
./scripts/restore.sh /var/backups/seat-reservation/backup_seat_reservation_20260415_020000.sql.gz

# Docker 环境恢复
docker exec -i seat-mysql mysql -u root -p$MYSQL_ROOT_PASSWORD seat_reservation < backup.sql
```

### 3. 验证恢复

```bash
# 检查表数量
mysql -u root -p -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='seat_reservation'"

# 检查关键数据
mysql -u root -p seat_reservation -e "SELECT COUNT(*) FROM users; SELECT COUNT(*) FROM reservations;"
```

## 备份策略

### 保留策略

- **每日备份**: 保留 30 天
- **每周备份**: 保留 12 周
- **每月备份**: 保留 12 个月

### 存储位置

1. **本地存储**: `/var/backups/seat-reservation/`
2. **远程存储**: S3/OSS（可选）
3. **异地备份**: 定期同步到异地服务器

## 备份验证

### 自动验证

备份脚本会自动验证：
- 备份文件完整性（gzip -t）
- 备份文件大小
- 备份日志记录

### 定期演练

建议每月进行一次恢复演练：

```bash
# 1. 创建测试数据库
mysql -u root -p -e "CREATE DATABASE seat_reservation_test"

# 2. 恢复到测试数据库
gunzip < backup.sql.gz | mysql -u root -p seat_reservation_test

# 3. 验证数据
mysql -u root -p seat_reservation_test -e "SELECT COUNT(*) FROM users"

# 4. 清理测试数据库
mysql -u root -p -e "DROP DATABASE seat_reservation_test"
```

## 监控告警

### 备份监控

配置监控脚本检查备份状态：

```bash
#!/bin/bash
# 检查最近一次备份时间
LATEST_BACKUP=$(ls -t /var/backups/seat-reservation/backup_*.sql.gz | head -1)
BACKUP_AGE=$(( ($(date +%s) - $(stat -c %Y "$LATEST_BACKUP")) / 3600 ))

if [ $BACKUP_AGE -gt 26 ]; then
    echo "警告: 最近一次备份已超过 26 小时"
    # 发送告警通知
fi
```

### 告警通知

- 备份失败时发送邮件/钉钉通知
- 备份文件损坏时发送告警
- 备份超过 24 小时未执行时告警

## 灾难恢复流程

### 完全恢复步骤

1. **评估损失**: 确认数据丢失范围
2. **选择备份**: 选择最近的可用备份
3. **停止服务**: 停止应用服务
4. **恢复数据**: 执行恢复脚本
5. **验证数据**: 检查数据完整性
6. **启动服务**: 重启应用服务
7. **功能测试**: 验证核心功能
8. **通知用户**: 告知服务恢复

### 预期恢复时间

- **RTO (Recovery Time Objective)**: < 1 小时
- **RPO (Recovery Point Objective)**: < 24 小时

## 最佳实践

1. **定期测试**: 每月至少测试一次恢复流程
2. **多地备份**: 备份文件存储在多个位置
3. **加密备份**: 敏感数据备份需加密
4. **文档更新**: 保持恢复文档最新
5. **权限控制**: 限制备份文件访问权限
6. **监控告警**: 配置备份监控和告警
7. **版本控制**: 保留多个版本的备份
