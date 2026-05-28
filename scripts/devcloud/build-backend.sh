#!/bin/bash
set -e

echo "=== 开始构建后端 ==="

cd backend

# 安装依赖
echo "安装Python依赖..."
pip install -r requirements.txt

# 代码检查
echo "运行代码质量检查..."
pip install black ruff
black --check app/ tests/ || echo "⚠️  代码格式检查警告"
ruff check app/ tests/ || echo "⚠️  代码风格检查警告"

# 构建Docker镜像
echo "构建Docker镜像..."
cd ..
docker build -t seat-reservation-backend:${BUILD_NUMBER:-latest} -f backend/Dockerfile backend/

# 标记镜像
echo "标记镜像..."
docker tag seat-reservation-backend:${BUILD_NUMBER:-latest} seat-reservation-backend:latest

echo "✅ 后端构建完成"
