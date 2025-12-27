"""RSS 订阅源相关的 Pydantic schemas"""
from datetime import datetime
import uuid

from pydantic import BaseModel, Field, HttpUrl


class FeedBase(BaseModel):
    """订阅源基础 schema"""
    name: str = Field(..., min_length=1, max_length=255)
    url: HttpUrl
    category: str | None = Field(None, max_length=255)
    fetch_interval_minutes: int = Field(default=1440, ge=30, le=10080)  # 30min - 7days


class FeedCreate(FeedBase):
    """创建订阅源"""
    pass


class FeedUpdate(BaseModel):
    """更新订阅源"""
    name: str | None = Field(None, min_length=1, max_length=255)
    category: str | None = None
    fetch_interval_minutes: int | None = Field(None, ge=30, le=10080)
    is_active: bool | None = None


class FeedInDB(FeedBase):
    """数据库中的订阅源"""
    id: uuid.UUID
    user_id: uuid.UUID
    is_active: bool
    last_fetched_at: datetime | None
    last_error: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class Feed(FeedInDB):
    """响应给客户端的订阅源"""
    recent_papers_count: int = 0


class FetchLogResponse(BaseModel):
    """抓取日志响应"""
    id: uuid.UUID
    status: str
    papers_fetched: int
    papers_new: int
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}
