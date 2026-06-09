#!/usr/bin/env bash
# MySQL 数据库恢复脚本。SQLite 本地库直接替换 .db 文件即可。

set -euo pipefail

# 配置
BACKUP_DIR="/var/backups/seat-reservation"
DB_NAME="${DB_NAME:-seat_reservation}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"

# 检查参数
if [ $# -eq 0 ]; then
    echo "用法: $0 <backup_file>"
    echo ""
    echo "可用的备份文件:"
    ls -lh "$BACKUP_DIR"/backup_${DB_NAME}_*.sql.gz 2>/dev/null | tail -10
    exit 1
fi

BACKUP_FILE="$1"

# 检查备份文件是否存在
if [ ! -f "$BACKUP_FILE" ]; then
    echo "错误: 备份文件不存在: $BACKUP_FILE"
    exit 1
fi

echo "[$(date)] 准备恢复数据库: $DB_NAME"
echo "[$(date)] 备份文件: $BACKUP_FILE"

# 验证备份文件
if ! gzip -t "$BACKUP_FILE" 2>/dev/null; then
    echo "错误: 备份文件损坏"
    exit 1
fi

if ! command -v mysql >/dev/null 2>&1; then
    echo "错误: mysql 客户端未安装，无法执行 MySQL 恢复"
    exit 1
fi

if ! command -v mysqldump >/dev/null 2>&1; then
    echo "错误: mysqldump 未安装，无法创建恢复前安全备份"
    exit 1
fi

# 确认操作
read -p "警告: 此操作将覆盖现有数据库。是否继续? (yes/no): " CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo "操作已取消"
    exit 0
fi

# 备份当前数据库（以防万一）
SAFETY_BACKUP="$BACKUP_DIR/safety_backup_$(date +%Y%m%d_%H%M%S).sql.gz"
echo "[$(date)] 创建安全备份: $SAFETY_BACKUP"

if [ -n "$DB_PASSWORD" ]; then
    mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" \
        --single-transaction "$DB_NAME" | gzip > "$SAFETY_BACKUP"
else
    mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
        --single-transaction "$DB_NAME" | gzip > "$SAFETY_BACKUP"
fi

# 执行恢复
echo "[$(date)] 开始恢复数据库..."

if [ -n "$DB_PASSWORD" ]; then
    gunzip < "$BACKUP_FILE" | mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME"
else
    gunzip < "$BACKUP_FILE" | mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" "$DB_NAME"
fi

# 检查恢复是否成功
if [ $? -eq 0 ]; then
    echo "[$(date)] 恢复成功"

    # 验证数据
    echo "[$(date)] 验证数据完整性..."
    if [ -n "$DB_PASSWORD" ]; then
        TABLE_COUNT=$(mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='$DB_NAME'")
    else
        TABLE_COUNT=$(mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='$DB_NAME'")
    fi

    echo "[$(date)] 数据库表数量: $TABLE_COUNT"

    if [ "$TABLE_COUNT" -gt 0 ]; then
        echo "[$(date)] 数据验证通过"
        echo "[$(date)] 安全备份保存在: $SAFETY_BACKUP"
    else
        echo "[$(date)] 警告: 数据库表数量为 0，可能恢复失败"
        exit 1
    fi
else
    echo "[$(date)] 错误: 恢复失败"
    echo "[$(date)] 安全备份保存在: $SAFETY_BACKUP"
    exit 1
fi

echo "[$(date)] 恢复完成"
