#!/bin/bash
# 生产环境启动前安全检查脚本

set -e

echo "========================================="
echo "生产环境安全检查"
echo "========================================="

# 检查环境变量
echo ""
echo "[1/5] 检查必需的环境变量..."

if [ "$APP_ENV" != "prod" ]; then
    echo "⚠️  警告: APP_ENV 不是 'prod'，当前值: ${APP_ENV:-未设置}"
fi

if [ -z "$JWT_SECRET" ] || [ "$JWT_SECRET" = "dev-jwt-secret-change-me" ]; then
    echo "❌ 错误: JWT_SECRET 未设置或使用默认值"
    echo "   请使用以下命令生成安全的密钥："
    echo "   python -c 'import secrets; print(secrets.token_urlsafe(32))'"
    exit 1
fi
echo "✅ JWT_SECRET 已正确配置"

if [ -z "$DATABASE_URL" ]; then
    echo "❌ 错误: DATABASE_URL 未设置"
    exit 1
fi

if [[ "$DATABASE_URL" == *"sqlite"* ]]; then
    echo "⚠️  警告: 生产环境使用 SQLite，建议使用 MySQL 或 PostgreSQL"
fi
echo "✅ DATABASE_URL 已配置"

# 检查 Redis
echo ""
echo "[2/5] 检查 Redis 连接..."
if [ -n "$REDIS_URL" ]; then
    if command -v redis-cli &> /dev/null; then
        if redis-cli -u "$REDIS_URL" ping > /dev/null 2>&1; then
            echo "✅ Redis 连接正常"
        else
            echo "⚠️  警告: Redis 连接失败，缓存功能将被禁用"
        fi
    else
        echo "⚠️  警告: redis-cli 未安装，跳过 Redis 检查"
    fi
else
    echo "⚠️  警告: REDIS_URL 未设置，缓存功能将被禁用"
fi

# 检查数据库连接
echo ""
echo "[3/5] 检查数据库连接..."
if python -c "
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
try:
    repo = create_sqlalchemy_repository('$DATABASE_URL')
    print('✅ 数据库连接正常')
except Exception as e:
    print(f'❌ 数据库连接失败: {e}')
    exit(1)
" 2>&1; then
    :
else
    exit 1
fi

# 检查数据库迁移
echo ""
echo "[4/5] 检查数据库迁移状态..."
if command -v alembic &> /dev/null; then
    if alembic current 2>&1 | grep -q "head"; then
        echo "✅ 数据库迁移已是最新版本"
    else
        echo "⚠️  警告: 数据库迁移不是最新版本"
        echo "   请运行: alembic upgrade head"
    fi
else
    echo "⚠️  警告: alembic 未安装，跳过迁移检查"
fi

# 检查端口占用
echo ""
echo "[5/5] 检查端口占用..."
PORT=${PORT:-8000}
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  警告: 端口 $PORT 已被占用"
    echo "   占用进程: $(lsof -Pi :$PORT -sTCP:LISTEN | tail -n 1)"
else
    echo "✅ 端口 $PORT 可用"
fi

echo ""
echo "========================================="
echo "安全检查完成！"
echo "========================================="
echo ""
echo "建议："
echo "1. 确保 JWT_SECRET 是强随机字符串"
echo "2. 使用 HTTPS 部署"
echo "3. 配置防火墙规则"
echo "4. 定期备份数据库"
echo "5. 监控系统资源使用情况"
echo ""
