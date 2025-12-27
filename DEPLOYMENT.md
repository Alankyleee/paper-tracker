# Zeabur 部署指南

本文档详细介绍如何在 Zeabur 平台上部署期刊 RSS 追踪平台。

## 前置要求

- GitHub 账号(用于代码托管)
- Zeabur 账号([https://zeabur.com](https://zeabur.com))
- 域名(可选,用于自定义访问地址)

## 架构概览

本应用需要部署 5 个服务:

1. **Postgres** - 数据库(带 pgvector 扩展)
2. **Redis** - 缓存和消息队列
3. **API** - FastAPI 后端服务
4. **Worker** - Celery 异步任务处理器
5. **Web** - Next.js 前端应用

另外需要一个 Beat 服务用于定时任务(可选,可以和 Worker 合并)。

## 部署步骤

### 第一步: 准备代码仓库

1. 将项目推送到 GitHub
2. 确保代码包含以下文件:
   - `apps/api/Dockerfile`
   - `apps/worker/Dockerfile`
   - `apps/web/Dockerfile`
   - `docker-compose.yml` (用于本地开发)

### 第二步: 创建 Zeabur 项目

1. 登录 Zeabur 控制台
2. 点击 "New Project"
3. 选择 GitHub 作为代码源
4. 授权 Zeabur 访问你的仓库
5. 选择刚创建的项目

### 第三步: 部署基础设施服务

#### 3.1 部署 Postgres

1. 点击 "Add Service"
2. 选择 "Prebuilt Service" -> "PostgreSQL"
3. 选择带 pgvector 的版本(如 `pgvector/pgvector:pg16`)
4. 部署后,点击服务查看连接信息:
   - Username
   - Password
   - Host
   - Port
   - Database

#### 3.2 部署 Redis

1. 点击 "Add Service"
2. 选择 "Prebuilt Service" -> "Redis"
3. 部署后查看连接信息

### 第四步: 部署 API 服务

1. 点击 "Add Service"
2. 选择 "Git Service"
3. 选择你的 GitHub 仓库
4. 配置服务:

**基本配置:**
- **Name**: `api`
- **Working Directory**: `apps/api`

**构建配置:**
- **Dockerfile 路径**: `Dockerfile`
- **Build Context**: `/`

**环境变量:**
```bash
# 数据库连接(替换为实际值)
DATABASE_URL=postgresql://username:password@host:port/dbname

# Redis 连接
REDIS_URL=redis://username:password@host:port

# Celery
CELERY_BROKER_URL=redis://username:password@host:port/1
CELERY_RESULT_BACKEND=redis://username:password@host:port/2

# 安全配置
SECRET_KEY=your-super-secret-key-min-32-characters-long
ENCRYPTION_KEY=your-fernet-encryption-key-32-bytes

# CORS(修改为你的前端域名)
CORS_ORIGINS=https://your-web-domain.zeabur.app

# RSS 抓取限制
RSS_FETCH_TIMEOUT=30
ALLOWED_HOSTS=*
BLOCKED_NETS=127.0.0.0/8,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16
```

**健康检查:**
- Path: `/health`
- Interval: `30s`
- Timeout: `10s`

**Pre-deploy Hook:**
```bash
alembic upgrade head
```

5. 点击 "Deploy"

### 第五步: 部署 Worker 服务

1. 点击 "Add Service"
2. 选择 "Git Service"
3. 配置服务:

**基本配置:**
- **Name**: `worker`
- **Working Directory**: `apps/worker`

**环境变量:** 与 API 相同,但不需要 `CORS_ORIGINS`

**启动命令:**
```bash
celery -A app.worker.celery_app worker --loglevel=info --concurrency=2
```

4. 点击 "Deploy"

### 第六步: 部署 Beat 服务(定时任务调度)

Beat 可以与 Worker 合并部署,或独立部署。这里使用独立部署:

1. 点击 "Add Service"
2. 选择 "Git Service"
3. 配置服务:

**基本配置:**
- **Name**: `beat`
- **Working Directory**: `apps/worker`

**环境变量:** 与 Worker 相同

**启动命令:**
```bash
celery -A app.worker.celery_app beat --loglevel=info
```

4. 点击 "Deploy"

### 第七步: 部署 Web 服务

1. 点击 "Add Service"
2. 选择 "Git Service"
3. 配置服务:

**基本配置:**
- **Name**: `web`
- **Working Directory**: `apps/web`

**构建配置:**
- **Build Command**: `npm run build`
- **Start Command**: `npm start`

**环境变量:**
```bash
NEXT_PUBLIC_API_URL=https://your-api-domain.zeabur.app
NEXT_PUBLIC_APP_NAME=期刊RSS追踪
```

4. 点击 "Deploy"

### 第八步: 配置自定义域名(可选)

1. 进入每个服务的设置
2. 选择 "Domains"
3. 添加自定义域名:
   - API: `api.yourdomain.com`
   - Web: `yourdomain.com` 或 `www.yourdomain.com`
4. 在域名 DNS 设置中添加 CNAME 记录指向 Zeabur

Zeabur 会自动配置 SSL 证书(Let's Encrypt)。

### 第九步: 服务依赖配置

在 Zeabur 控制台配置服务依赖关系,确保启动顺序:

1. **API** 依赖: Postgres, Redis
2. **Worker** 依赖: Postgres, Redis
3. **Beat** 依赖: Postgres, Redis
4. **Web** 依赖: API

这样 Zeabur 会按正确顺序启动服务。

## 验证部署

1. **检查 API 健康状态**
   ```bash
   curl https://your-api-domain.zeabur.app/health
   ```

2. **访问前端**
   打开浏览器访问 `https://your-web-domain.zeabur.app`

3. **查看日志**
   在 Zeabur 控制台查看各服务的实时日志

4. **测试注册**
   - 注册新用户
   - 添加 RSS 订阅
   - 手动触发抓取
   - 查看论文列表

## 监控和日志

### Zeabur 内置功能

1. **实时日志**: 在控制台查看每个服务的日志
2. **资源监控**: CPU、内存、网络使用情况
3. **告警**: 配置资源使用告警

### 推荐外部监控

1. **Sentry**: 错误追踪
   - 在后端添加 `sentry-sdk`
   - 设置 `SENTRY_DSN` 环境变量

2. **Uptime Kuma**: 服务可用性监控
   - 部署 Uptime Kuma
   - 配置各服务的健康检查端点

## 数据库备份

Zeabur Postgres 服务会自动处理备份,但建议额外配置:

1. 定期导出数据库:
   ```bash
   pg_dump $DATABASE_URL > backup_$(date +%Y%m%d).sql
   ```

2. 配置 Cron Job 定期执行备份任务

## 性能优化

### API 服务

1. **增加 Worker 数量**: 根据负载调整
2. **启用缓存**: 使用 Redis 缓存热点数据
3. **数据库索引**: 确保常用查询字段有索引

### Worker 服务

1. **调整并发数**: `--concurrency=4`
2. **任务预取**: `--prefetch-multiplier=4`

### Web 服务

1. **启用 CDN**: 静态资源使用 CDN
2. **图片优化**: 使用 Next.js Image 组件
3. **代码分割**: 利用动态导入

## 故障排查

### API 服务无法启动

1. 检查环境变量是否正确
2. 查看日志中的错误信息
3. 确认数据库和 Redis 服务正常运行
4. 验证数据库迁移是否成功

### Worker 无法连接 Redis

1. 检查 Redis 连接字符串
2. 确认 Redis 服务在运行
3. 验证网络连接

### RSS 抓取失败

1. 检查 RSS URL 是否可访问
2. 查看 Worker 日志中的错误信息
3. 确认没有触发 SSRF 防护
4. 验证 RSS 格式是否正确

### AI 功能不可用

1. 检查 AI 提供商配置
2. 验证 API Key 是否有效
3. 查看网络连接(如需访问外部 API)
4. 检查 API 配额是否用尽

## 成本优化

Zeabur 免费套餐包含:
- 512MB RAM
- 1 GB 存储
- 一定带宽

对于生产环境,建议:

1. **API 服务**: 512MB - 1GB RAM
2. **Worker 服务**: 256MB - 512MB RAM
3. **Beat 服务**: 128MB - 256MB RAM
4. **Web 服务**: 512MB - 1GB RAM
5. **Postgres**: 512MB - 2GB RAM(根据数据量)
6. **Redis**: 128MB - 256MB RAM

优化建议:
- 使用 Zeabur 的自动扩缩容
- 非高峰期降低 Worker 并发数
- 定期清理旧日志和数据
- 使用对象存储(S3)存储附件

## 更新部署

当代码更新后:

1. 推送代码到 GitHub
2. 在 Zeabur 控制台点击对应服务的 "Redeploy"
3. 或启用 "Auto deploy" 自动部署

对于需要数据库迁移的更新:
```bash
# 在 API 服务的 Pre-deploy Hook 中添加
alembic upgrade head
```

## 安全最佳实践

1. **环境变量**:
   - 不要在代码中硬编码密钥
   - 使用 Zeabur 的环境变量管理
   - 定期轮换 SECRET_KEY 和 ENCRYPTION_KEY

2. **API 访问**:
   - 配置严格的 CORS 策略
   - 启用速率限制
   - 使用 HTTPS

3. **数据库**:
   - 使用强密码
   - 限制数据库只允许内网访问
   - 定期备份

4. **日志**:
   - 不记录敏感信息(API key、密码等)
   - 定期清理旧日志

## 支持

如有问题:
- 查看 [Zeabur 文档](https://zeabur.com/docs)
- 提交 GitHub Issue
- 加入社区讨论
