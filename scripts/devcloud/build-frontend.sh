#!/bin/bash
set -e

echo "=== 开始构建前端 ==="

cd frontend

# 安装依赖
echo "安装npm依赖..."
npm install

# 代码检查
echo "运行代码检查..."
npm run lint || echo "⚠️  代码检查警告"

# 类型检查
echo "运行类型检查..."
npm run build 2>&1 | tee build.log

# 检查构建是否成功
if [ $? -ne 0 ]; then
    echo "❌ 构建失败"
    exit 1
fi

# 打包构建产物
echo "打包构建产物..."
tar -czf dist.tar.gz dist/

# 生成构建信息
cat > dist/build-info.json <<EOF
{
  "buildNumber": "${BUILD_NUMBER:-local}",
  "buildTime": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "gitCommit": "$(git rev-parse HEAD 2>/dev/null || echo 'unknown')",
  "gitBranch": "$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'unknown')"
}
EOF

echo "✅ 前端构建完成"
echo "📦 构建产物: dist.tar.gz ($(du -h dist.tar.gz | cut -f1))"
