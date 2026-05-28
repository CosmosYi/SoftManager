#!/bin/bash
set -e

echo "=== 开始前端测试 ==="

cd frontend

# 安装依赖
echo "安装npm依赖..."
npm install

# 运行单元测试
echo "运行单元测试..."
npm test 2>&1 | tee test.log

# 检查测试结果
if [ $? -ne 0 ]; then
    echo "❌ 测试失败"
    exit 1
fi

# 生成测试报告
echo "生成测试报告..."
mkdir -p ../test-reports/frontend
cp -r coverage ../test-reports/frontend/ 2>/dev/null || true

# 统计测试结果
PASSED=$(grep -oP '\d+(?= passed)' test.log || echo "0")
echo "📈 测试结果: ${PASSED} 通过"

echo "✅ 前端测试完成"
