# DevCloud 流水线配置指南

## 概述

本文档详细说明如何在华为云DevCloud上配置自习座位预约系统的完整CI/CD流水线。

## 前置准备

### 1. 注册DevCloud账号

访问 https://www.huaweicloud.com/devcloud/ 注册账号并创建项目。

### 2. 创建Scrum项目

1. 登录DevCloud
2. 点击"创建项目"
3. 选择"Scrum"模板
4. 填写项目信息：
   - 项目名称：自习座位预约系统
   - 项目描述：软件过程管理课程项目
5. 邀请团队成员加入项目

### 3. 代码仓库托管

1. 在DevCloud中创建代码仓库
2. 将本地代码推送到DevCloud仓库：

```bash
git remote add devcloud <DevCloud仓库地址>
git push devcloud main
```

## 流水线配置

### 阶段一：编译构建

#### 后端构建任务

**任务名称**: backend-build

**构建步骤**:

```bash
# 1. 安装依赖
cd backend
pip install -r requirements.txt

# 2. 代码格式检查（可选）
pip install black ruff
black --check app/ tests/ || true
ruff check app/ tests/ || true

# 3. 构建Docker镜像
cd ..
docker build -t seat-reservation-backend:${BUILD_NUMBER} -f backend/Dockerfile backend/

# 4. 推送镜像到镜像仓库
docker tag seat-reservation-backend:${BUILD_NUMBER} swr.cn-north-4.myhuaweicloud.com/seat-reservation/backend:${BUILD_NUMBER}
docker push swr.cn-north-4.myhuaweicloud.com/seat-reservation/backend:${BUILD_NUMBER}
```

**构建环境**:
- 操作系统: Ubuntu 20.04
- Python版本: 3.11
- Docker: 已安装

**构建产物**:
- Docker镜像: `backend:${BUILD_NUMBER}`

#### 前端构建任务

**任务名称**: frontend-build

**构建步骤**:

```bash
# 1. 安装依赖
cd frontend
npm install

# 2. 代码检查
npm run lint || true

# 3. 构建生产版本
npm run build

# 4. 打包构建产物
tar -czf dist.tar.gz dist/

# 5. 上传到对象存储（可选）
# obs-cli upload dist.tar.gz obs://seat-reservation-frontend/
```

**构建环境**:
- 操作系统: Ubuntu 20.04
- Node.js版本: 18.x
- npm: 已安装

**构建产物**:
- 静态文件: `dist.tar.gz`

### 阶段二：自动化测试

#### 后端测试任务

**任务名称**: backend-test

**测试步骤**:

```bash
# 1. 安装依赖
cd backend
pip install -r requirements.txt
pip install pytest pytest-cov

# 2. 启动Redis服务（如果需要）
# docker run -d --name redis -p 6379:6379 redis:7-alpine

# 3. 运行测试
export REDIS_URL=redis://localhost:6379/0
python -m pytest tests/ -v --cov=app --cov-report=xml --cov-report=html --cov-report=term

# 4. 生成测试报告
mkdir -p test-reports
cp coverage.xml test-reports/
cp -r htmlcov test-reports/
```

**测试环境**:
- Python 3.11
- Redis 7.x（可选）

**测试报告**:
- 覆盖率报告: `test-reports/coverage.xml`
- HTML报告: `test-reports/htmlcov/`

**质量门禁**:
- 测试通过率: 100%
- 代码覆盖率: > 70%

#### 前端测试任务

**任务名称**: frontend-test

**测试步骤**:

```bash
# 1. 安装依赖
cd frontend
npm install

# 2. 运行单元测试
npm test

# 3. 运行E2E测试（可选）
# npm run test:e2e

# 4. 生成测试报告
mkdir -p test-reports
cp -r coverage test-reports/
```

**测试环境**:
- Node.js 18.x
- Chrome/Chromium（用于E2E测试）

**测试报告**:
- 单元测试报告: `test-reports/coverage/`

**质量门禁**:
- 测试通过率: 100%

### 阶段三：部署

#### 测试环境部署

**任务名称**: deploy-test

**部署步骤**:

```bash
# 1. 连接到测试服务器
ssh deploy@test-server

# 2. 拉取最新镜像
docker pull swr.cn-north-4.myhuaweicloud.com/seat-reservation/backend:${BUILD_NUMBER}

# 3. 更新docker-compose配置
cd /opt/seat-reservation
cat > docker-compose.yml <<EOF
version: '3.8'
services:
  backend:
    image: swr.cn-north-4.myhuaweicloud.com/seat-reservation/backend:${BUILD_NUMBER}
    ports:
      - "8000:8000"
    environment:
      - APP_ENV=test
      - DATABASE_URL=mysql://user:pass@mysql:3306/seat_reservation_test
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - mysql
      - redis

  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: seat_reservation_test
      MYSQL_USER: user
      MYSQL_PASSWORD: pass
    volumes:
      - mysql-data:/var/lib/mysql

  redis:
    image: redis:7-alpine
    volumes:
      - redis-data:/data

volumes:
  mysql-data:
  redis-data:
EOF

# 4. 启动服务
docker-compose up -d

# 5. 运行数据库迁移
docker-compose exec backend alembic upgrade head

# 6. 健康检查
sleep 10
curl -f http://localhost:8000/health || exit 1
```

**部署环境**:
- 服务器: 测试环境
- 域名: test.seat-reservation.example.com

**部署策略**: 滚动更新

#### 生产环境部署

**任务名称**: deploy-prod

**部署步骤**:

```bash
# 1. 备份当前版本
ssh deploy@prod-server "cd /opt/seat-reservation && docker-compose exec mysql mysqldump -u root -p\$MYSQL_ROOT_PASSWORD seat_reservation > backup_$(date +%Y%m%d_%H%M%S).sql"

# 2. 蓝绿部署
ssh deploy@prod-server <<'ENDSSH'
cd /opt/seat-reservation

# 启动新版本（绿环境）
docker-compose -f docker-compose.green.yml pull
docker-compose -f docker-compose.green.yml up -d

# 等待服务就绪
sleep 30

# 健康检查
curl -f http://localhost:8001/health || exit 1

# 切换流量（更新Nginx配置）
sudo cp nginx.conf.green /etc/nginx/sites-enabled/seat-reservation
sudo nginx -s reload

# 停止旧版本（蓝环境）
docker-compose -f docker-compose.blue.yml down

# 将绿环境标记为蓝环境
mv docker-compose.yml docker-compose.blue.yml
mv docker-compose.green.yml docker-compose.yml
ENDSSH
```

**部署环境**:
- 服务器: 生产环境
- 域名: seat-reservation.example.com

**部署策略**: 蓝绿部署

**审批流程**:
- 需要项目负责人审批
- 需要测试环境验证通过

## 完整流水线编排

### 流水线配置文件

创建 `.devcloud/pipeline.yml`:

```yaml
name: 自习座位预约系统流水线
version: 1.0

triggers:
  - type: push
    branches:
      - main
      - develop
  - type: pull_request
    branches:
      - main

stages:
  - name: 构建
    jobs:
      - name: 后端构建
        script: ./scripts/devcloud/build-backend.sh
        artifacts:
          - backend-image
      - name: 前端构建
        script: ./scripts/devcloud/build-frontend.sh
        artifacts:
          - frontend-dist

  - name: 测试
    depends_on: [构建]
    jobs:
      - name: 后端测试
        script: ./scripts/devcloud/test-backend.sh
        quality_gate:
          coverage: 70
          pass_rate: 100
      - name: 前端测试
        script: ./scripts/devcloud/test-frontend.sh
        quality_gate:
          pass_rate: 100

  - name: 部署测试环境
    depends_on: [测试]
    condition: branch == 'develop'
    jobs:
      - name: 部署到测试环境
        script: ./scripts/devcloud/deploy-test.sh
        environment: test

  - name: 部署生产环境
    depends_on: [测试]
    condition: branch == 'main'
    approval_required: true
    jobs:
      - name: 部署到生产环境
        script: ./scripts/devcloud/deploy-prod.sh
        environment: production
```

## 脚本文件

### 1. 后端构建脚本

创建 `scripts/devcloud/build-backend.sh`:

```bash
#!/bin/bash
set -e

echo "=== 开始构建后端 ==="

cd backend

# 安装依赖
pip install -r requirements.txt

# 代码检查
pip install black ruff
black --check app/ tests/ || echo "代码格式检查警告"
ruff check app/ tests/ || echo "代码风格检查警告"

# 构建Docker镜像
cd ..
docker build -t seat-reservation-backend:${BUILD_NUMBER} -f backend/Dockerfile backend/

echo "=== 后端构建完成 ==="
```

### 2. 后端测试脚本

创建 `scripts/devcloud/test-backend.sh`:

```bash
#!/bin/bash
set -e

echo "=== 开始后端测试 ==="

cd backend

# 安装测试依赖
pip install -r requirements.txt
pip install pytest pytest-cov

# 运行测试
export REDIS_URL=redis://localhost:6379/0
python -m pytest tests/ -v --cov=app --cov-report=xml --cov-report=term

# 检查覆盖率
COVERAGE=$(python -c "import xml.etree.ElementTree as ET; tree = ET.parse('coverage.xml'); print(tree.getroot().attrib['line-rate'])")
echo "代码覆盖率: ${COVERAGE}"

if (( $(echo "$COVERAGE < 0.7" | bc -l) )); then
    echo "错误: 代率低于70%"
    exit 1
fi

echo "=== 后端测试完成 ==="
```

### 3. 前端构建脚本

创建 `scripts/devcloud/build-frontend.sh`:

```bash
#!/bin/bash
set -e

echo "=== 开始构建前端 ==="

cd frontend

# 安装依赖
npm install

# 代码检查
npm run lint || echo "代码检查警告"

# 构建
npm run build

# 打包
tar -czf dist.tar.gz dist/

echo "=== 前端构建完成 ==="
```

### 4. 前端测试脚本

创建 `scripts/devcloud/test-frontend.sh`:

```bash
#!/bin/bash
set -e

echo "=== 开始前端测试 ==="

cd frontend

# 安装依赖
npm install

# 运行测试
npm test

echo "=== 前端测试完成 ==="
```

## 环境变量配置

在DevCloud项目设置中：

### 测试环境

```
APP_ENV=test
DATABASE_URL=mysql://user:pass@mysql-test:3306/seat_reservation_test
REDIS_URL=redis://redis-test:6379/0
JWT_SECRET=<生成的测试密钥>
```

### 生产环境

```
APP_ENV=prod
DATABASE_URL=mysql://user:pass@mysql-prod:3306/seat_reservation
REDIS_URL=redis://redis-prod:6379/0
JWT_SECRET=<生成的生产密钥>
```

## 监控和告警

### 配置告警规则

1. 构建失败告警
2. 测试失败告警
3. 部署失败告警
4. 代码覆盖率低于阈值告警

### 通知渠道

- 邮件通知
- 企业微信/钉钉通知
- DevCloud站内消息

## 最佳实践

1. **小步提交**: 保持每次提交的改动较小，便于问题定位
2. **编写测试**: 新功能必须包含测试用例
3. **代码审查**: PR需要至少一人审查通过
4. **版打上版本标签
5. **回滚计划**: 每次部署前准备好回滚方案

## 故障排查

### 构建失败

1. 检查依赖是否正确安装
2. 查看构建日志定位错误
3. 本地复现问题

### 测试失败

1. 查看测试报告
2. 本地运行失败的测试
3. 检查测试环境配置

### 部署失败

1. 检查服务器连接
2. 验证环境变量配置
3. 查看服务日志
4. 执行健康检查

## 附录

### A. DevCloud资源链接

- DevCloud官网: https://www.huaweicloud.com/devcloud/
- 文档中心: https://support.huaweicloud.com/devcloud/index.html
- 流水线配置: https://support.huaweicloud.com/usermanual-cloudbuild/

### B. 联系方式

- 技术支持: devcloud@huaweicloud.com
- 项目负责人: [填写联系方式]

### C. 变更记录

| 日期 | 版本 | 变更内容 | 作者 |
|------|------|---------|------|
| 2026-04-19 | 1.0 | 初始版本 | 开发团队 |
