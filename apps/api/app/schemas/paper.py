"""论文相关的 Pydantic schemas"""
from datetime import date, datetime
import uuid

from pydantic import BaseModel, Field, HttpUrl


class PaperBase(BaseModel):
    """论文基础 schema"""
    title: str = Field(..., min_length=1, max_length=1024)
    link: HttpUrl
    authors: list[str] | None = None
    abstract: str | None = None
    published_date: date | None = None
    doi: str | None = Field(None, max_length=255)
    keywords: list[str] | None = None
    categories: list[str] | None = None
    journal_name: str | None = None
    journal_volume: str | None = None
    journal_issue: str | None = None
    pages: str | None = None


class PaperCreate(PaperBase):
    """手动创建论文"""
    feed_id: uuid.UUID | None = None


class PaperUpdate(BaseModel):
    """更新论文 (用户字段)"""
    is_read: bool | None = None
    is_favorite: bool | None = None
    user_notes: str | None = None
    user_tags: list[str] | None = None


class PaperInDB(PaperBase):
    """数据库中的论文"""
    id: uuid.UUID
    feed_id: uuid.UUID | None
    user_id: uuid.UUID
    metadata_enhanced: bool
    metadata_enriched_at: datetime | None
    is_read: bool
    is_favorite: bool
    user_notes: str | None
    user_tags: list[str] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class Paper(PaperInDB):
    """响应给客户端的论文"""
    feed_info: dict | None = None  # {id, name}
    ai_summary: dict | None = None


class PaperListResponse(BaseModel):
    """论文列表响应"""
    items: list[Paper]
    total: int
    page: int
    size: int
    aggregations: dict | None = None  # 聚合信息 (如按分类、期刊)


class AISummaryResponse(BaseModel):
    """AI 摘要响应"""
    paper_id: uuid.UUID
    summary: dict
    model_used: str
    generated_at: datetime

    model_config = {"from_attributes": True}
