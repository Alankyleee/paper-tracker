"""AI 提供商相关的 Pydantic schemas"""
from datetime import datetime
import uuid

from pydantic import BaseModel, Field, HttpUrl


class AIProviderBase(BaseModel):
    """AI 提供商基础 schema"""
    provider: str = Field(..., pattern="^(openai|anthropic|deepseek|google|mistral|custom)$")
    model_name: str = Field(..., min_length=1, max_length=100)
    base_url: str | None = None
    is_default: bool = False


class AIProviderCreate(AIProviderBase):
    """创建 AI 提供商配置"""
    api_key: str = Field(..., min_length=10, max_length=500)


class AIProviderUpdate(BaseModel):
    """更新 AI 提供商配置"""
    model_name: str | None = Field(None, min_length=1, max_length=100)
    base_url: str | None = None
    api_key: str | None = Field(None, min_length=10, max_length=500)
    is_default: bool | None = None


class AIProviderInDB(AIProviderBase):
    """数据库中的 AI 提供商"""
    id: uuid.UUID
    user_id: uuid.UUID
    api_key_encrypted: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AIProvider(AIProviderInDB):
    """响应给客户端的 AI 提供商 (隐藏加密的 API key)"""
    api_key_encrypted: str | None = None  # 不返回


class SupportedModelsResponse(BaseModel):
    """支持的模型列表"""
    openai: list[str] = ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"]
    anthropic: list[str] = ["claude-3-5-sonnet-20241022", "claude-3-haiku-20240307"]
    deepseek: list[str] = ["deepseek-chat", "deepseek-coder"]
    google: list[str] = ["gemini-1.5-pro", "gemini-1.5-flash"]
    mistral: list[str] = ["mistral-large", "mistral-7b"]
