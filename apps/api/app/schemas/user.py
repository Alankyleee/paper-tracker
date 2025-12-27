"""用户相关的 Pydantic schemas"""
from datetime import datetime
import uuid

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """用户基础 schema"""
    email: EmailStr


class UserCreate(UserBase):
    """用户创建 schema"""
    password: str = Field(..., min_length=8, max_length=100)


class UserUpdate(BaseModel):
    """用户更新 schema"""
    email: EmailStr | None = None


class UserInDB(UserBase):
    """数据库中的用户"""
    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class User(UserInDB):
    """响应给客户端的用户"""
    pass


class UserLogin(BaseModel):
    """用户登录"""
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT Token 响应"""
    access_token: str
    token_type: str = "bearer"
    user: User


class TokenPayload(BaseModel):
    """Token payload"""
    sub: str | None = None
    exp: int | None = None
