# API 接口清单

## 认证相关 (Authentication)

### POST /api/v1/auth/register
- 注册新用户
- Request: `{ email, password }`
- Response: `{ user_id, email, access_token }`

### POST /api/v1/auth/login
- 用户登录
- Request: `{ email, password }`
- Response: `{ access_token, token_type, user }`

### GET /api/v1/auth/me
- 获取当前用户信息
- Headers: `Authorization: Bearer {token}`
- Response: `{ id, email, created_at }`

---

## RSS 订阅管理 (Feeds)

### GET /api/v1/feeds
- 获取用户的所有订阅
- Query: `?page=1&size=20&active=true`
- Response: `{ items: [], total, page, size }`

### POST /api/v1/feeds
- 创建新订阅
- Request: `{ name, url, category, fetch_interval_minutes }`
- Validation:
  - URL 格式校验
  - SSRF 防护: 禁止内网 IP, 限制超时
  - 验证是否为有效 RSS feed (可选, 异步验证)
- Response: `{ id, name, url, category, is_active, last_fetched_at }`

### GET /api/v1/feeds/{feed_id}
- 获取订阅详情
- Response: `{ ...feed, recent_papers_count, last_error }`

### PUT /api/v1/feeds/{feed_id}
- 更新订阅
- Request: `{ name?, category?, fetch_interval_minutes?, is_active? }`
- Response: `{ ...updated_feed }`

### DELETE /api/v1/feeds/{feed_id}
- 删除订阅 (级联删除 papers? 或保留 papers)
- Response: `{ message: "Feed deleted" }`

### POST /api/v1/feeds/{feed_id}/fetch
- 手动触发 RSS 抓取
- Response: `{ task_id, status: "queued" }`

### GET /api/v1/feeds/{feed_id}/logs
- 获取抓取日志
- Query: `?limit=10`
- Response: `[{ status, papers_fetched, error_message, completed_at }]`

---

## 论文管理 (Papers)

### GET /api/v1/papers
- 获取论文列表 (支持筛选、排序、搜索)
- Query:
  - `?page=1&size=20`
  - `&feed_id=xxx` (按订阅筛选)
  - `&is_read=true` (已读状态)
  - `&is_favorite=true` (收藏)
  - `&category=AI` (研究领域)
  - `&keywords=LLM` (关键词匹配)
  - `&authors=John` (作者匹配)
  - `&journal=Nature` (期刊名)
  - `&published_after=2024-01-01` (日期范围)
  - `&search=deep learning` (全文搜索 FTS)
  - `&sort=published_date` (published_date / created_at / relevance)
  - `&order=desc`
- Response: `{ items: [], total, page, size, aggregations }`

### GET /api/v1/papers/{paper_id}
- 获取论文详情
- Response: `{ ...paper, feed_info, ai_summary? }`

### PUT /api/v1/papers/{paper_id}
- 更新论文 (用户字段)
- Request: `{ is_read?, is_favorite?, user_notes?, user_tags? }`
- Response: `{ ...updated_paper }`

### DELETE /api/v1/papers/{paper_id}
- 删除论文
- Response: `{ message: "Paper deleted" }`

### POST /api/v1/papers
- 手动添加论文 (不从 RSS)
- Request: `{ title, link, authors, abstract, doi, published_date, ... }`
- 自动尝试元数据增强 (如果提供 DOI)
- Response: `{ ...paper }`

### POST /api/v1/papers/{paper_id}/enhance
- 手动触发元数据增强
- 通过 DOI 从 Crossref/出版社 API 补全元数据
- Response: `{ task_id, status: "pending" }`

---

## AI 功能

### POST /api/v1/papers/{paper_id}/summarize
- 为单篇论文生成结构化摘要
- Request: `{ model_config_id? }` (可选, 使用默认模型)
- Response: `{ summary: { key_points, methods, conclusions, innovations, limitations, reproducibility_notes }, model_used }`

### GET /api/v1/papers/{paper_id}/summary
- 获取已生成的摘要
- Response: `{ ...summary, generated_at, model_used }`

### POST /api/v1/chat/sessions
- 创建对话会话
- Request: `{ title?, model_config_id? }`
- Response: `{ id, title, model_config, created_at }`

### GET /api/v1/chat/sessions
- 获取所有会话
- Response: `{ items: [] }`

### DELETE /api/v1/chat/sessions/{session_id}
- 删除会话

### POST /api/v1/chat/sessions/{session_id}/messages
- 发送消息 (RAG 检索 + AI 回答)
- Request: `{ content, search_options? }`
  - `search_options`: `{ limit_papers?, date_range?, categories?, keywords? }`
- Response:
  - Stream (SSE):
    ```
    data: {"type":"start","message_id":"xxx"}
    data: {"type":"citations","papers":[{id,title,link,snippet}]}
    data: {"type":"content","content":"部分回答"}
    data: {"type":"content","content":"继续..."}
    data: {"type":"end","message_id":"xxx","full_content":"...","citations":[]}
    ```
  - 或非流式 (fallback): `{ message_id, content, citations, created_at }`

### GET /api/v1/chat/sessions/{session_id}/messages
- 获取会话历史
- Response: `{ items: [{ id, role, content, citations, created_at }] }`

---

## AI 模型配置 (AI Providers)

### GET /api/v1/ai/providers
- 获取用户配置的所有 AI 提供商
- Response: `{ items: [] }`

### POST /api/v1/ai/providers
- 添加新的 AI 提供商配置
- Request:
  ```
  {
    provider: "openai" | "anthropic" | "deepseek" | "google" | "mistral" | "custom",
    model_name: "gpt-4o",
    base_url: "https://...", // 可选, custom 时必填
    api_key: "sk-...",
    is_default: true
  }
  ```
- 加密存储 api_key
- Response: `{ id, provider, model_name, api_key_encrypted: "****", is_default }`

### PUT /api/v1/ai/providers/{provider_id}
- 更新配置
- Request: `{ model_name?, base_url?, api_key?, is_default? }`
- Response: `{ ...updated }`

### DELETE /api/v1/ai/providers/{provider_id}
- 删除配置

### GET /api/v1/ai/providers/supported
- 获取支持的模型列表 (系统内置推荐)
- Response:
  ```
  {
    openai: ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
    anthropic: ["claude-3-5-sonnet-20241022", "claude-3-haiku-20240307"],
    deepseek: ["deepseek-chat", "deepseek-coder"],
    google: ["gemini-1.5-pro"],
    mistral: ["mistral-large", "mistral-7b"]
  }
  ```

---

## 系统任务 (Tasks/Jobs)

### GET /api/v1/tasks/{task_id}
- 查询任务状态 (异步任务, 如 RSS 抓取、元数据增强)
- Response: `{ id, status, result, error, created_at, completed_at }`

---

## 健康检查与监控

### GET /health
- 健康检查
- Response: `{ status: "ok", version, dependencies: { db: "ok", redis: "ok" } }`

### GET /metrics
- Prometheus 格式指标 (可选)
- Response: text/plain

---

## OpenAPI 文档

### GET /docs
- Swagger UI (交互式文档)

### GET /openapi.json
- OpenAPI Schema

---

## 错误响应格式

所有错误响应遵循统一格式:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input",
    "details": {
      "url": "Invalid RSS URL format"
    }
  }
}
```

### 常见错误码
- `VALIDATION_ERROR`: 请求参数校验失败
- `AUTHENTICATION_ERROR`: 未认证或 token 无效
- `AUTHORIZATION_ERROR`: 权限不足
- `NOT_FOUND`: 资源不存在
- `CONFLICT`: 资源冲突 (如重复 DOI)
- `RATE_LIMIT_EXCEEDED`: 超出速率限制
- `EXTERNAL_SERVICE_ERROR`: 外部服务错误 (如 RSS 不可用)
- `AI_PROVIDER_ERROR`: AI 服务错误
- `INTERNAL_ERROR`: 服务器内部错误

---

## 速率限制 (Rate Limiting)

- 默认: 100 requests/minute/user
- 特殊端点:
  - `/chat/**`: 30 requests/minute
  - `/papers/*/summarize`: 10 requests/minute

响应头:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1735206000
```
