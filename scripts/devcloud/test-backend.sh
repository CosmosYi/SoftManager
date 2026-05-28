#!/bin/bash
set -e

echo "=== 开始后端测试 ==="

cd backend

# 安装测试依赖
echo "安装测试依赖..."
pip install -r requirements.txt
pip install pytest pytest-cov

# 运行测试
echo "运行测试套件..."
export REDIS_URL=${REDIS_URL:-redis://localhost:6379/0}
export APP_ENV=test
python -m pytest tests/ -v --cov=app --cov-report=xml --cov-report=term --cov-report=html

# 生成测试报告
echo "生成测试报告..."
mkdir -p ../test-reports
cp coverage.xml ../test-reports/
cp -r htmlcov ../test-reports/ 2>/dev/null || true

# 检查覆盖率
if [ -f coverage.xml ]; then
    COVERAGE=$(python -c "import xml.etree.ElementTree as ET; tree = ET.parse('coverage.xml'); root = tree.getroot(); print(float(root.attrib.get('line-rate', 0)) * 100)")
    echo "📊 代码覆盖率: ${COVERAGE}%"

    if (( $(echo "$COVERAGE < 70" | bc -l) )); then
        echo "❌ 错误: 代码覆盖率低于70%"
        exit 1
    fi
fi

# 统计测试结果
PASSED=$(grep -oP '\d+(?= passed)' <<< "$(pytest tests/ -v 2>&1)" || echo "0")
FAILED=$(grep -oP '\d+(?= failed)' <<< "$(pytest tests/ -v 2>&1)" || echo "0")

echo "📈 测试结果: ${PASSED} 通过, ${FAILED} 失败"

if [ "$FAILED" != "0" ]; then
    echo "❌ 测试失败"
    exit 1
fi

echo "✅ 后端测试完成"
