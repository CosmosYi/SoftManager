#!/usr/bin/env bash
# MySQL 数据库备份脚本。SQLite 本地库直接复制 .db 文件即可。

set -euo pipefail

# 配置
BACKUP_DIR="/var/backups/seat-reservation"
RETENTION_DAYS=30
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="${DB_NAME:-seat_reservation}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"

# 创建备份目录
mkdir -p "$BACKUP_DIR"

# 备份文件名
BACKUP_FILE="$BACKUP_DIR/backup_${DB_NAME}_${DATE}.sql.gz"

echo "[$(date)] 开始备份数据库: $DB_NAME"

# 执行备份
if ! command -v mysqldump >/dev/null 2>&1; then
    echo "错误: mysqldump 未安装，无法执行 MySQL 备份"
    exit 1
fi

if [ -n "$DB_PASSWORD" ]; then
    mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" \
        --single-transaction \
        --routines \
        --triggers \
        --events \
        "$DB_NAME" | gzip > "$BACKUP_FILE"
else
    mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
        --single-transaction \
        --routines \
        --triggers \
        --events \
        "$DB_NAME" | gzip > "$BACKUP_FILE"
fi

# 检查备份是否成功
if [ $? -eq 0 ]; then
    echo "[$(date)] 备份成功: $BACKUP_FILE"

    # 验证备份文件
    if gzip -t "$BACKUP_FILE" 2>/dev/null; then
        echo "[$(date)] 备份文件验证通过"

        # 记录备份大小
        BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
        echo "[$(date)] 备份大小: $BACKUP_SIZE"
    else
        echo "[$(date)] 错误: 备份文件损坏"
        exit 1
    fi
else
    echo "[$(date)] 错误: 备份失败"
    exit 1
fi

# 清理旧备份
echo "[$(date)] 清理 $RETENTION_DAYS 天前的备份"
find "$BACKUP_DIR" -name "backup_${DB_NAME}_*.sql.gz" -mtime +$RETENTION_DAYS -delete

# 列出当前备份
echo "[$(date)] 当前备份列表:"
ls -lh "$BACKUP_DIR"/backup_${DB_NAME}_*.sql.gz 2>/dev/null | tail -5

# 可选: 上传到远程存储（S3/OSS）
if [ -n "$S3_BUCKET" ]; then
    echo "[$(date)] 上传备份到 S3: $S3_BUCKET"
    aws s3 cp "$BACKUP_FILE" "s3://$S3_BUCKET/backups/" || echo "警告: S3 上传失败"
fi

echo "[$(date)] 备份完成"
