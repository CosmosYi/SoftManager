#!/bin/bash
set -e

echo "=== 开始部署到测试环境 ==="

# 配置
TEST_SERVER=${TEST_SERVER:-"test.seat-reservation.example.com"}
DEPLOY_USER=${DEPLOY_USER:-"deploy"}
DEPLOY_PATH=${DEPLOY_PATH:-"/opt/seat-reservation"}

echo "目标服务器: ${TEST_SERVER}"
echo "部署路径: ${DEPLOY_PATH}"

# 检查SSH连接
echo "检查服务器连接..."
ssh -o ConnectTimeout=10 ${DEPLOY_USER}@${TEST_SERVER} "echo '连接成功'" || {
    echo "❌ 无法连接到测试服务器"
    exit 1
}

# 部署后端
echo "部署后端服务..."
ssh ${DEPLOY_USER}@${TEST_SERVER} <<'ENDSSH'
cd ${DEPLOY_PATH}

# 拉取最新镜像
docker pull seat-reservation-backend:${BUILD_NUMBER:-latest}

# 更新docker-compose配置
cat > docker-compose.test.yml <<EOF
version: '3.8'
services:
  backend:
    image: seat-reservation-backend:${BUILD_NUMBER:-latest}
    ports:
      - "8000:8000"
    environment:
      - APP_ENV=test
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      - mysql
      - redis
    restart: unless-stopped

  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: seat_reservation_test
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    volumes:
      - mysql-test-data:/var/lib/mysql
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis-test-data:/data
    restart: unless-stopped

volumes:
  mysql-test-data:
  redis-test-data:
EOF

# 启动服务
docker-compose -f docker-compose.test.yml up -d

# 等待服务启动
echo "等待服务启动..."
sleep 15

# 运行数据库迁移
docker-compose -f docker-compose.test.yml exec -T backend alembic upgrade head

ENDSSH

# 健康检查
echo "执行健康检查..."
for i in {1..10}; do
    if curl -f http://${TEST_SERVER}:8000/health; then
        echo "✅ 健康检查通过"
        break
    fi
    echo "等待服务就绪... ($i/10)"
    sleep 5
done

# 验证部署
echo "验证部署..."
HEALTH_STATUS=$(curl -s http://${TEST_SERVER}:8000/health | jq -r '.status' 2>/dev/null || echo "unknown")

if [ "$HEALTH_STATUS" = "healthy" ]; then
    echo "✅ 测试环境部署成功"
    echo "🌐 访问地址: http://${TEST_SERVER}:8000"
else
    echo "❌ 部署验证失败"
    exit 1
fi
