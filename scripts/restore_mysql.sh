#!/bin/bash

# MySQL 数据库恢复脚本
# 用法: ./restore_mysql.sh <备份文件路径> [数据库名]

set -e

# 配置
DB_USER="${DB_USER:-seat_app}"
DB_PASS="${DB_PASS:-your_password}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"
BACKUP_FILE="$1"
DB_NAME="${2:-seat_reservation}"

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

# 检查参数
if [ -z "$BACKUP_FILE" ]; then
    log_error "请指定备份文件路径"
    echo "用法: $0 <备份文件路径> [数据库名]"
    echo "示例: $0 /var/backups/mysql/seat_reservation_20260419_020000.sql.gz"
    exit 1
fi

# 检查备份文件是否存在
if [ ! -f "$BACKUP_FILE" ]; then
    log_error "备份文件不存在: $BACKUP_FILE"
    exit 1
fi

# 检查 mysql 客户端是否安装
if ! command -v mysql &> /dev/null; then
    log_error "mysql 客户端未安装，请先安装 MySQL 客户端工具"
    exit 1
fi

# 确认恢复操作
log_warn "警告：此操作将覆盖数据库 $DB_NAME 的所有数据！"
read -p "确认要恢复吗？(yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    log_info "操作已取消"
    exit 0
fi

# 执行恢复
log_info "开始恢复数据库: $DB_NAME"
log_info "备份文件: $BACKUP_FILE"

if [[ "$BACKUP_FILE" == *.gz ]]; then
    # 压缩文件
    log_info "解压并恢复..."
    if gunzip < "$BACKUP_FILE" | mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASS" "$DB_NAME"; then
        log_info "恢复完成"
    else
        log_error "恢复失败"
        exit 1
    fi
else
    # 未压缩文件
    log_info "恢复中..."
    if mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASS" "$DB_NAME" < "$BACKUP_FILE"; then
        log_info "恢复完成"
    else
        log_error "恢复失败"
        exit 1
    fi
fi

# 验证恢复
log_info "验证数据库表..."
TABLE_COUNT=$(mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASS" -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='$DB_NAME'" 2>/dev/null || echo "0")
log_info "数据库 $DB_NAME 包含 $TABLE_COUNT 个表"

log_info "恢复任务完成"
