# 数据模型设计

## 核心表结构

### 1. users (用户表)
```sql
- id: UUID (PK)
- email: String (unique, indexed)
- hashed_password: String
- created_at: Timestamp
- updated_at: Timestamp
- is_active: Boolean
```

### 2. ai_providers (AI 配置表)
```sql
- id: UUID (PK)
- user_id: UUID (FK -> users.id)
- provider: Enum (openai, anthropic, deepseek, google, mistral, custom)
- model_name: String
- base_url: String (nullable, 用于自定义 endpoint)
- api_key_encrypted: String (加密存储)
- is_default: Boolean
- created_at: Timestamp
```

### 3. feeds (RSS 订阅源)
```sql
- id: UUID (PK)
- user_id: UUID (FK -> users.id)
- name: String (订阅源名称，如"Nature最新期刊")
- url: String (RSS URL, validated)
- category: String (研究领域/分类)
- fetch_interval_minutes: Integer (默认 1440 = daily)
- is_active: Boolean
- last_fetched_at: Timestamp (nullable)
- last_error: Text (nullable)
- created_at: Timestamp
```

### 4. papers (论文表)
```sql
- id: UUID (PK)
- feed_id: UUID (FK -> feeds.id, nullable - 可手动添加)
- title: String (indexed, 用于 FTS)
- link: String (论文访问链接)
- authors: JSONB Array (["Author One", "Author Two"])
- abstract: Text (用于 FTS)
- published_date: Date (indexed)
- doi: String (nullable, unique, indexed) - 用于元数据增强
- keywords: JSONB Array (["AI", "Machine Learning"])
- categories: JSONB Array (["Computer Science", "AI"])
- journal_name: String (nullable)
- journal_volume: String (nullable)
- journal_issue: String (nullable)
- pages: String (nullable)

- 元数据增强标记
- metadata_enhanced: Boolean (default False)
- metadata_enriched_at: Timestamp (nullable)

- 向量检索 (pgvector)
- embedding: Vector(1536) (nullable, OpenAI ada-002 dimension)

- 用户交互
- user_id: UUID (FK -> users.id, 论文所有者)
- is_read: Boolean (default False)
- is_favorite: Boolean (default False)
- user_notes: Text (nullable)
- user_tags: JSONB Array (用户自定义标签)

- 时间戳
- created_at: Timestamp
- updated_at: Timestamp

Indexes:
- idx_papers_user_id (user_id)
- idx_papers_feed_id (feed_id)
- idx_papers_published_date (published_date DESC)
- idx_papers_doi (doi) - unique
- idx_papers_title_fts (GIN to_tsvector('english', title))
- idx_papers_abstract_fts (GIN to_tsvector('english', abstract))
- idx_papers_embedding (embedding ivfflat)
```

### 5. fetch_logs (RSS 抓取日志)
```sql
- id: UUID (PK)
- feed_id: UUID (FK -> feeds.id)
- status: Enum (success, failed, partial)
- papers_fetched: Integer
- papers_new: Integer
- error_message: Text (nullable)
- started_at: Timestamp
- completed_at: Timestamp
```

### 6. chat_sessions (对话会话)
```sql
- id: UUID (PK)
- user_id: UUID (FK -> users.id)
- title: String (自动生成或用户编辑)
- model_config_id: UUID (FK -> ai_providers.id)
- created_at: Timestamp
- updated_at: Timestamp
```

### 7. chat_messages (对话消息)
```sql
- id: UUID (PK)
- session_id: UUID (FK -> chat_sessions.id)
- role: Enum (user, assistant, system)
- content: Text
- citations: JSONB Array (引用的论文: [{paper_id, title, link}])
- created_at: Timestamp

Indexes:
- idx_chat_messages_session_id (session_id)
```

### 8. enrichment_tasks (元数据增强任务队列)
```sql
- id: UUID (PK)
- paper_id: UUID (FK -> papers.id)
- doi: String
- status: Enum (pending, processing, completed, failed, not_found)
- retry_count: Integer (default 0)
- error_message: Text (nullable)
- created_at: Timestamp
- updated_at: Timestamp
```

## 关系图

```
users (1) ----< (N) ai_providers
  |
  +----< (1) feeds
  |            |
  |            +----< (1) papers
  |
  +----< (1) chat_sessions
                  |
                  +----< (1) chat_messages

papers (1) ----< (1) enrichment_tasks
```

## 扩展性考虑

### 未来可能的表
- `teams`: 团队协作
- `team_members`: 团队成员
- `paper_shares`: 论文分享
- `notifications`: 通知 (邮件/微信)
- `pdf_downloads`: PDF 下载记录
- `annotations`: 论文批注
- `reading_lists`: 阅读列表

### 索引优化策略
1. **查询热点**: user_id + published_date (论文列表)
2. **全文搜索**: title + abstract (GIN 索引)
3. **向量检索**: embedding (ivfflat)
4. **去重**: doi (unique index)
5. **DOI 查询**: doi (B-tree index, 用于元数据增强)
