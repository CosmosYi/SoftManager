# DevCloud 快速开始指南

## 第一步：创建DevCloud项目

1. 访问 https://www.huaweicloud.com/devcloud/
2. 使用学校邮箱注册账号
3. 创建Scrum项目：
   - 项目名称：自习座位预约系统
   - 项目模板：Scrum
   - 项目描述：软件过程管理课程项目

## 第二步：配置代码仓库

### 创建代码仓库

1. 在DevCloud项目中，进入"代码 > 代码托管"
2. 点击"新建仓库"
3. 填写仓库信息：
   - 仓库名称：seat-reservation-system
   - 仓库类型：普通仓库
   - 是否开源：否

### 推送代码到DevCloud

```bash
# 添加DevCloud远程仓库
git remote add devcloud <你的DevCloud仓库地址>

# 推送代码
git push devcloud main
```

## 第三步：配置编译构建

### 创建后端构建任务

1. 进入"构建 > 编译构建"
2. 点击"新建任务"
3. 配置构建任务：

**基本信息**:
- 任务名称：backend-build
- 代码源：选择刚创建的代码仓库
- 分支：main

**构建步骤**:

```bash
# 进入后端目录
cd backend

# 安装依赖
pip3 install -r requirements.txt

# 代码检查（可选）
pip3 install black ruff
black --check app/ tests/ || true
ruff check app/ tests/ || true

# 构建完成
echo "后端构建完成"
```

**构建环境**:
- 操作系统：Ubuntu 20.04
- Python版本：3.11

### 创建前端构建任务

1. 点击"新建任务"
2. 配置构建任务：

**基本信息**:
- 任务名称：frontend-build
- 代码源：选择代码仓库
- 分支：main

**构建步骤**:

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 构建
npm run build

# 打包
tar -czf dist.tar.gz dist/

echo "前端构建完成"
```

**构建环境**:
- 操作系统：Ubuntu 20.04
- Node.js版本：18.x

## 第四步：配置测试任务

### 创建后端测试任务

1. 进入"测试 > 测试管理"
2. 创建测试计划：
   - 计划名称：后端自动化测试
   - 测试类型：接口测试

3. 配置测试执行：

```bash
cd backend

# 安装依赖
pip3 install -r requirements.txt
pip3 install pytest pytest-cov

# 运行测试
python3 -m pytest tests/ -v --cov=app --cov-report=xml --cov-report=term

# 检查测试结果
if [ $? -eq 0 ]; then
    echo "✅ 所有测试通过"
else
    echo "❌ 测试失败"
    exit 1
fi
```

### 创建前端测试任务

```bash
cd frontend

# 安装依赖
npm install

# 运行测试
npm test

# 检查测试结果
if [ $? -eq 0 ]; then
    echo "✅ 所有测试通过"
else
    echo "❌ 测试失败"
    exit 1
fi
```

## 第五步：配置流水线

### 创建流水线

1. 进入"流水线"
2. 点击"创建流水线"
3. 选择"自定义流水线"

### 配置流水线阶段

#### 阶段1：构建

添加任务：
- 后端构建（backend-build）
- 前端构建（frontend-build）

并行执行：是

#### 阶段2：测试

添加任务：
- 后端测试
- 前端测试

并行执行：是

前置条件：构建阶段成功

#### 阶段3：部署（可选）

添加任务：
- 部署到测试环境

前置条件：测试阶段成功

### 配置触发器

1. 代码提交触发：
   - 分支：main, develop
   - 触发条件：代码推送

2. 定时触发（可选）：
   - 每天凌晨2点执行

## 第六步：配置环境变量

### 测试环境变量

在流水线设置中添加环境变量：

```
APP_ENV=test
DATABASE_URL=sqlite:///./test.db
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=test-secret-key-change-in-production
```

### 生产环境变量（敏感信息）

使用DevCloud的"密钥管理"功能：

1. 进入"设置 > 密钥管理"
2. 添加密钥：
   - JWT_SECRET
   - DATABASE_URL
   - REDIS_URL

## 第七步：运行流水线

### 手动触发

1. 进入"流水线"
2. 找到创建的流水线
3. 点击"执行"

### 自动触发

推送代码到main或develop分支：

```bash
git add .
git commit -m "feat: 添加新功能"
git push devcloud main
```

## 第八步：查看执行结果

### 查看构建日志

1. 进入流水线执行记录
2. 点击具体的执行记录
3. 查看各阶段的执行日志

### 查看测试报告

1. 进入"测试 > 测试报告"
2. 查看测试覆盖率和测试结果

### 查看部署状态

1. 进入"部署"
2. 查看部署历史和状态

## 常见问题

### Q1: 构建失败怎么办？

**A**: 
1. 查看构建日志，定位错误信息
2. 检查依赖是否正确安装
3. 本地复现问题并修复
4. 重新推送代码触发构建

### Q2: 测试失败怎么办？

**A**:
1. 查看测试报告，找到失败的测试用例
2. 本地运行失败的测试
3. 修复代码后重新提交

### Q3: 如何查看代码覆盖率？

**A**:
1. 在测试任务中配置生成覆盖率报告
2. 在测试报告中查看覆盖率数据
3. 确保覆盖率 > 70%

### Q4: 如何配置通知？

**A**:
1. 进入"设置 > 通知设置"
2. 配置邮件/企业微信通知
3. 选择通知事件：构建失败、测试失败等

## 最佳实践

### 1. 分支策略

- `main`: 生产分支，只接受经过测试的代码
- `develop`: 开发分支，日常开发在此分支
- `feature/*`: 功能分支，开发新功能
- `hotfix/*`: 紧急修复分支

### 2. 提交规范

使用约定式提交（Conventional Commits）：

```
feat: 添加用户登录功能
fix: 修复预约冲突检测bug
docs: 更新API文档
test: 添加预约服务测试
refactor: 重构数据库查询逻辑
```

### 3. 代码审查

- 所有代码必须通过PR审查
- 至少一人审查通过才能合并
- 确保CI/CD流水线通过

### 4. 测试覆盖

- 新功能必须包含测试用例
- 保持测试覆盖率 > 70%
- 关键业务逻辑覆盖率 > 80%

## 下一步

完成以上配置后，你的DevCloud流水线就配置完成了！

接下来可以：

1. 📝 编写用户故事和需求
2. 🎯 配置Sprint计划
3. 📊 使用看板管理任务
4. 📈 查看项目进度和统计

## 参考资源

- [DevCloud官方文档](https://support.huaweicloud.com/devcloud/index.html)
- [流水线配置指南](https://support.huaweicloud.com/usermanual-cloudbuild/)
- [项目详细文档](./DEVCLOUD_PIPELINE.md)

## 技术支持

如有问题，请联系：
- DevCloud技术支持：devcloud@huaweicloud.com
- 项目组内部支持：查看项目README
