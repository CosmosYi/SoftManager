#!/bin/bash
set -e

echo "=== 开始部署到生产环境 ==="

# 配置
PROD_SERVER=${PROD_SERVER:-"prod.seat-reservation.example.com"}
DEPLOY_USER=${DEPLOY_USER:-"deploy"}
DEPLOY_PATH=${DEPLOY_PATH:-"/opt/seat-reservation"}

echo "⚠️  警告: 即将部署到生产环境"
echo "目标服务器: ${PROD_SERVER}"
echo "部署路径: ${DEPLOY_PATH}"

# 检查SSH连接
echo "检查服务器连接..."
ssh -o ConnectTimeout=10 ${DEPLOY_USER}@${PROD_SERVER} "echo '连接成功'" || {
    echo "❌ 无法连接到生产服务器"
    exit 1
}

# 备份当前版本
echo "备份当前数据库..."
BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"
ssh ${DEPLOY_USER}@${PROD_SERVER} <<ENDSSH
cd ${DEPLOY_PATH}
docker-compose exec -T mysql mysqldump -u root -p\${MYSQL_ROOT_PASSWORD} seat_reservation > ${BACKUP_FILE}
echo "✅ 备份完成: ${BACKUP_FILE}"
ENDSSH

# 蓝绿部署
echo "执行蓝绿部署..."
ssh ${DEPLOY_USER}@${PROD_SERVER} <<'ENDSSH'
cd ${DEPLOY_PATH}

# 拉取新版本镜像
docker pull seat-reservation-backend:${BUILD_NUMBER:-latest}

# 创建绿环境配置
cat > docker-compose.green.yml <<EOF
version: '3.8'
services:
  backend:
    image: seat-reservation-backend:${BUILD_NUMBER:-latest}
    ports:
      - "8001:8000"
    environment:
      - APP_ENV=prod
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
      MYSQL_DATABASE: seat_reservation
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    volumes:
      - mysql-prod-data:/var/lib/mysql
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis-prod-data:/data
    restart: unless-stopped

volumes:
  mysql-prod-data:
  redis-prod-data:
EOF

# 启动绿环境
echo "启动新版本（绿环境）..."
docker-compose -f docker-compose.green.yml up -d

# 等待服务就绪
echo "等待服务启动..."
sleep 30

# 运行数据库迁移
docker-compose -f docker-compose.green.yml exec -T backend alembic upgrade head

ENDSSH

# 健康检查
echo "执行健康检查..."
for i in {1..10}; do
    if curl -f http://${PROD_SERVER}:8001/health; then
        echo "✅ 新版本健康检查通过"
        break
    fi
    echo "等待服务就绪... ($i/10)"
    sleep 5

    if [ $i -eq 10 ]; then
        echo "❌ 健康检查失败，回滚部署"
        ssh ${DEPLOY_USER}@${PROD_SERVER} "cd ${DEPLOY_PATH} && docker-compose -f docker-compose.green.yml down"
        exit 1
    fi
done

# 切换流量
echo "切换流量到新版本..."
ssh ${DEPLOY_USER}@${PROD_SERVER} <<'ENDSSH'
cd ${DEPLOY_PATH}

# 更新Nginx配置
sudo tee /etc/nginx/sites-enabled/seat-reservation <<EOF
upstream backend {
    server localhost:8001;
}

server {
    listen 80;
    server_name ${PROD_SERVER};

    location /api {
        proxy_pass http://backend;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }

    location / {
        root /var/www/seat-reservation;
        try_files \$uri \$uri/ /index.html;
    }
}
EOF

# 重载Nginx
sudo nginx -t && sudo nginx -s reload

# 停止旧版本（蓝环境）
if [ -f docker-compose.yml ]; then
    echo "停止旧版本..."
    docker-compose down
fi

# 将绿环境标记为当前版本
mv docker-compose.green.yml docker-compose.yml

ENDSSH

# 最终验证
echo "最终验证..."
sleep 5
HEALTH_STATUS=$(curl -s http://${PROD_SERVER}/api/health | jq -r '.status' 2>/dev/null || echo "unknown")

if [ "$HEALTH_STATUS" = "healthy" ]; then
    echo "✅ 生产环境部署成功"
    echo "🌐 访问地址: http://${PROD_SERVER}"
    echo "📊 监控地址: http://${PROD_SERVER}/metrics"
else
    echo "❌ 最终验证失败"
    exit 1
fi

echo "=== 部署完成 ==="
