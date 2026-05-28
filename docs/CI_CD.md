# CI/CD 流水线说明

## 概述

本项目使用 GitHub Actions 实现持续集成和持续部署（CI/CD）。

## 工作流程

### 触发条件

- **Push**: 推送到 `main` 或 `develop` 分支
- **Pull Request**: 针对 `main` 或 `develop` 分支的 PR

### 流水线阶段

#### 1. Test（测试）

- 运行所有单元测试和集成测试
- 生成测试覆盖率报告
- 上传覆盖率到 Codecov
- 需要 Redis 服务支持

**运行命令**:
```bash
pytest tests/ -v --cov=app --cov-report=xml
```

#### 2. Lint（代码质量检查）

- **Black**: 代码格式检查
- **Ruff**: 代码风格和潜在问题检查
- **mypy**: 类型检查（可选）

**运行命令**:
```bash
black --check app/ tests/
ruff check app/ tests/
mypy app/ --ignore-missing-imports
```

#### 3. Security（安全扫描）

- **Safety**: 检查依赖包已知漏洞
- **Bandit**: Python 代码安全扫描

**运行命令**:
```bash
safety check --json
bandit -r app/ -f json
```

#### 4. Build（构建镜像）

- 构建 Docker 镜像
- 推送到 Docker Hub（仅 main 分支）
- 使用 GitHub Actions 缓存加速构建

#### 5. Deploy（部署）

- **Staging**: `develop` 分支自动部署到测试环境
- **Production**: `main` 分支自动部署到生产环境
- 需要配置 GitHub Environments

## 本地运行

### 代码格式化

```bash
cd backend
black app/ tests/
```

### 代码检查

```bash
ruff check app/ tests/ --fix
```

### 类型检查

```bash
mypy app/ --ignore-missing-imports
```

### 运行测试

```bash
pytest tests/ -v --cov=app
```

### 安全扫描

```bash
safety check
bandit -r app/
```

## 配置要求

### GitHub Secrets

需要在 GitHub 仓库设置以下 Secrets：

- `DOCKER_USERNAME`: Docker Hub 用户名
- `DOCKER_PASSWORD`: Docker Hub 密码或访问令牌

### GitHub Environments

配置以下环境：

1. **staging**
   - URL: https://staging.seat-reservation.example.com
   - 保护规则: 无需审批

2. **production**
   - URL: https://seat-reservation.example.com
   - 保护规则: 需要审批

## 代码质量标准

### 测试覆盖率

- 目标: > 70%
- 核心业务逻辑: > 80%

### 代码风格

- 遵循 PEP 8 规范
- 行长度: 120 字符
- 使用 Black 自动格式化

### 安全要求

- 无高危漏洞
- 依赖包及时更新
- 通过 Bandit 安全扫描

## 部署策略

### Staging 环境

- 自动部署 `develop` 分支
- 用于功能测试和集成测试
- 可以使用测试数据

### Production 环境

- 自动部署 `main` 分支
- 需要人工审批
- 建议使用蓝绿部署或金丝雀发布

## 故障排查

### 测试失败

1. 检查测试日志
2. 本地运行失败的测试
3. 检查依赖版本

### 构建失败

1. 检查 Dockerfile
2. 验证依赖安装
3. 检查构建缓存

### 部署失败

1. 检查环境配置
2. 验证部署脚本
3. 检查服务健康状态

## 最佳实践

1. **提交前检查**: 运行 `black` 和 `ruff` 格式化代码
2. **编写测试**: 新功能必须包含测试用例
3. **小步提交**: 保持提交粒度小且专注
4. **代码审查**: PR 需要至少一人审查
5. **版本标签**: 发布时打上版本标签
6. **变更日志**: 维护 CHANGELOG.md

## 监控和告警

- 测试失败会发送通知
- 部署失败会发送告警
- 安全扫描发现高危漏洞会告警

## 扩展

### 添加新的检查

在 `.github/workflows/ci-cd.yml` 中添加新的 job：

```yaml
new-check:
  name: New Check
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - name: Run new check
      run: |
        # 检查命令
```

### 自定义部署脚本

修改 `deploy-staging` 或 `deploy-production` job 中的部署步骤。
