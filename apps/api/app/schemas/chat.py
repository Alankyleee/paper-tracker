"""聊天相关的 Pydantic schemas"""
from datetime import datetime
import uuid

from pydantic import BaseModel, Field


class ChatSessionBase(BaseModel):
    """对话会话基础 schema"""
    title: str = Field(..., min_length=1, max_length=255)


class ChatSessionCreate(ChatSessionBase):
    """创建对话会话"""
    model_config_id: uuid.UUID | None = None


class ChatSessionInDB(ChatSessionBase):
    """数据库中的对话会话"""
    id: uuid.UUID
    user_id: uuid.UUID
    model_config_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatSession(ChatSessionInDB):
    """响应给客户端的对话会话"""
    message_count: int = 0


class ChatMessageBase(BaseModel):
    """对话消息基础 schema"""
    content: str = Field(..., min_length=1, max_length=10000)


class ChatMessageCreate(ChatMessageBase):
    """创建对话消息"""
    search_options: dict | None = None  # RAG 搜索选项


class ChatMessageInDB(ChatMessageBase):
    """数据库中的对话消息"""
    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    citations: list[dict] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatMessage(ChatMessageInDB):
    """响应给客户端的对话消息"""
    pass


class Citation(BaseModel):
    """引用"""
    paper_id: uuid.UUID
    title: str
    link: str
    snippet: str | None = None


class ChatResponse(BaseModel):
    """聊天响应 (非流式)"""
    message_id: uuid.UUID
    content: str
    citations: list[Citation]
    created_at: datetime


class ChatStreamEvent(BaseModel):
    """聊天流式事件"""
    type: str  # start, citations, content, end
    data: dict
