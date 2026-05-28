#!/bin/bash

# MySQL 数据库备份脚本
# 用法: ./backup_mysql.sh [数据库名]

set -e

# 配置
DB_USER="${DB_USER:-seat_app}"
DB_PASS="${DB_PASS:-your_password}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"
DB_NAME="${1:-seat_reservation}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/mysql}"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/${DB_NAME}_$DATE.sql.gz"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查 mysqldump 是否安装
if ! command -v mysqldump &> /dev/null; then
    log_error "mysqldump 未安装，请先安装 MySQL 客户端工具"
    exit 1
fi

# 创建备份目录
if [ ! -d "$BACKUP_DIR" ]; then
    log_info "创建备份目录: $BACKUP_DIR"
    mkdir -p "$BACKUP_DIR"
fi

# 检查磁盘空间
AVAILABLE_SPACE=$(df -BM "$BACKUP_DIR" | awk 'NR==2 {print $4}' | sed 's/M//')
if [ "$AVAILABLE_SPACE" -lt 1000 ]; then
    log_warn "磁盘空间不足 1GB，当前可用: ${AVAILABLE_SPACE}MB"
fi

# 执行备份
log_info "开始备份数据库: $DB_NAME"
log_info "备份文件: $BACKUP_FILE"

if mysqldump \
    -h "$DB_HOST" \
    -P "$DB_PORT" \
    -u "$DB_USER" \
    -p"$DB_PASS" \
    --single-transaction \
    --routines \
    --triggers \
    --events \
    --set-gtid-purged=OFF \
    "$DB_NAME" | gzip > "$BACKUP_FILE"; then

    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    log_info "备份完成: $BACKUP_FILE (大小: $BACKUP_SIZE)"
else
    log_error "备份失败"
    exit 1
fi

# 删除过期备份
log_info "清理 $RETENTION_DAYS 天前的备份文件"
DELETED_COUNT=$(find "$BACKUP_DIR" -name "${DB_NAME}_*.sql.gz" -mtime +$RETENTION_DAYS -delete -print | wc -l)
if [ "$DELETED_COUNT" -gt 0 ]; then
    log_info "已删除 $DELETED_COUNT 个过期备份文件"
else
    log_info "没有需要清理的过期备份"
fi

# 列出当前所有备份
log_info "当前备份列表:"
ls -lh "$BACKUP_DIR/${DB_NAME}_"*.sql.gz 2>/dev/null || log_warn "没有找到备份文件"

log_info "备份任务完成"
