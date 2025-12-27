"""AI 提供商配置模型"""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models import User, ChatSession


class AIProvider(Base, IDMixin, TimestampMixin):
    """AI 提供商配置表"""

    __tablename__ = "ai_providers"

    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)  # openai, anthropic, etc.
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(2048))  # 用于自定义 endpoint
    api_key_encrypted: Mapped[str] = mapped_column(String(500), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="ai_providers")
    chat_sessions: Mapped[list["ChatSession"]] = relationship(
        "ChatSession", back_populates="model_config"
    )
