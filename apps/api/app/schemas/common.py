"""通用 schemas"""
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field


DataT = TypeVar("DataT")


class APIResponse(BaseModel, Generic[DataT]):
    """通用 API 响应"""
    success: bool = True
    message: str | None = None
    data: DataT | None = None


class PaginatedResponse(BaseModel, Generic[DataT]):
    """分页响应"""
    items: list[DataT]
    total: int
    page: int
    size: int
    pages: int = Field(..., description="总页数")


class ErrorResponse(BaseModel):
    """错误响应"""
    error: dict


class ErrorDetail(BaseModel):
    """错误详情"""
    code: str
    message: str
    details: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str = "0.1.0"
    dependencies: dict[str, str]


class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    id: str
    status: str  # pending, processing, completed, failed
    result: dict | None = None
    error: str | None = None
    created_at: str
    completed_at: str | None = None
