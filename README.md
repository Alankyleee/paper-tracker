# 期刊 RSS 追踪与 AI 对话平台

一个现代化的期刊论文追踪系统,支持 RSS 订阅、AI 摘要生成和智能对话检索。

## 功能特性

- 📚 **RSS 订阅管理**: 添加/管理多个期刊 RSS 源,自动抓取最新论文
- 🤖 **AI 智能摘要**: 为单篇论文生成结构化摘要(要点、方法、结论等)
- 💬 **RAG 智能对话**: 基于向量检索的对话式论文检索和问答
- 🔌 **可插拔 AI 模型**: 支持多个 LLM 提供商(OpenAI/Anthropic/DeepSeek/等)
- 🏷️ **论文管理**: 标签、收藏、已读状态、笔记等功能
- 🔍 **全文搜索**: 基于 Postgres FTS 的快速论文搜索

## 技术架构

### 后端
- **FastAPI**: 现代异步 Python Web 框架
- **SQLAlchemy**: ORM + Alembic 迁移
- **Postgres + pgvector**: 主数据库 + 向量检索
- **Redis**: Celery 任务队列
- **Celery**: 异步任务处理(RSS 抓取、元数据增强)
- **feedparser**: RSS 解析

### 前端
- **Next.js 14**: React 框架(App Router)
- **TypeScript**: 类型安全
- **Tailwind CSS**: 样式
- **Zustand**: 状态管理
- **React Query**: 数据获取

## 快速开始

### 本地开发

1. **克隆项目**
```bash
git clone <repo-url>
cd 期刊追踪rss
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件,填写必要的配置
```

3. **生成加密密钥**
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# 将生成的密钥填入 .env 的 ENCRYPTION_KEY
```

4. **启动服务**
```bash
# 使用 Docker Compose (推荐)
docker-compose up -d

# 或手动启动
# 1. 启动 Postgres + Redis
docker-compose up -d postgres redis

# 2. 启动后端 API
cd apps/api
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload

# 3. 启动 Celery Worker
cd apps/worker
pip install -e .
celery -A app.worker.celery_app worker --loglevel=info

# 4. 启动 Celery Beat (定时任务)
celery -A app.worker.celery_app beat --loglevel=info

# 5. 启动前端
cd apps/web
npm install
npm run dev
```

5. **访问应用**
- 前端: http://localhost:3000
- API 文档: http://localhost:8000/docs

### 首次使用

1. 注册账号
2. 在 "RSS 订阅" 页面添加期刊订阅源
3. 点击 "刷新" 按钮手动抓取,或等待定时任务自动抓取
4. 在 "论文列表" 查看抓取的论文
5. 配置 AI 模型后,可使用 AI 摘要和对话功能

## Zeabur 部署

### 准备工作

1. fork 本项目到你的 GitHub
2. 在 [Zeabur](https://zeabur.com) 注册账号

### 部署步骤

#### 1. 部署 Postgres + Redis

在 Zeabur 控制台:
- 添加服务 -> Postgres (选择 pgvector 版本)
- 添加服务 -> Redis

记录连接信息。

#### 2. 部署 API 后端

- 添加服务 -> 选择 GitHub 仓库
- 工作目录: `apps/api`
- 环境变量:
```bash
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
CELERY_BROKER_URL=redis://...
CELERY_RESULT_BACKEND=redis://...
SECRET_KEY=<your-secret-key>
ENCRYPTION_KEY=<your-encryption-key>
CORS_ORIGINS=https://your-domain.com
```

#### 3. 部署 Worker

- 添加服务 -> GitHub 仓库
- 工作目录: `apps/worker`
- 环境变量: 同 API(不需要 CORS_ORIGINS)

#### 4. 部署 Beat

- 添加服务 -> GitHub 仓库
- 工作目录: `apps/worker`
- 启动命令: `celery -A app.worker.celery_app beat --loglevel=info`
- 环境变量: 同 Worker

#### 5. 部署前端

- 添加服务 -> GitHub 仓库
- 工作目录: `apps/web`
- 构建命令: `npm run build`
- 启动命令: `npm start`
- 环境变量:
```bash
NEXT_PUBLIC_API_URL=https://your-api-domain.com
```

#### 6. 配置域名和 SSL

在 Zeabur 控制台为每个服务配置自定义域名,Zeabur 会自动配置 SSL。

### 数据库迁移

部署 API 后,需要运行数据库迁移:

在 Zeabur API 服务的控制台执行:
```bash
alembic upgrade head
```

或通过 Zeabur 的 "Pre-deploy Command" 设置。

## 常见问题

### RSS 抓取失败

1. 检查 RSS URL 是否正确
2. 查看抓取日志了解错误原因
3. 确认网站没有反爬虫限制
4. 考虑添加请求间隔和重试机制

### AI 功能不可用

1. 在 "设置" 页面配置 AI 提供商和 API Key
2. 确认 API Key 有效且有足够配额
3. 检查网络连接(如需访问 OpenAI API)

### 向量检索不工作

1. 确认数据库安装了 pgvector 扩展
2. 运行论文嵌入生成任务
3. 检查 embedding 字段是否有数据

## 开发指南

### 目录结构

```
期刊追踪rss/
├── apps/
│   ├── api/          # FastAPI 后端
│   │   ├── app/
│   │   │   ├── api/          # API 路由
│   │   │   ├── core/         # 配置、安全
│   │   │   ├── models/       # 数据库模型
│   │   │   ├── schemas/      # Pydantic schemas
│   │   │   ├── services/     # 业务逻辑
│   │   │   └── worker/       # Celery tasks
│   │   └── alembic/          # 数据库迁移
│   ├── worker/       # Celery Worker (独立部署)
│   └── web/          # Next.js 前端
├── docs/             # 文档
└── docker-compose.yml
```

### 添加新功能

1. **后端 API**: 在 `apps/api/app/api/` 添加新路由
2. **数据库模型**: 修改 `apps/api/app/models/`,运行 `alembic revision --autogenerate -m "description"`
3. **前端页面**: 在 `apps/web/app/` 添加新页面
4. **Celery 任务**: 在 `apps/api/app/worker/tasks.py` 添加新任务

### 运行测试

```bash
# 后端测试
cd apps/api
pytest

# 前端测试
cd apps/web
npm test
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request!
