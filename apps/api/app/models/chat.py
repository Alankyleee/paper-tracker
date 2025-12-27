"""聊天会话和消息模型"""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models import User, AIProvider, Paper


class ChatSession(Base, IDMixin, TimestampMixin):
    """对话会话表"""

    __tablename__ = "chat_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    model_config_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="chat_sessions")
    model_config: Mapped["AIProvider | None"] = relationship("AIProvider", back_populates="chat_sessions")
    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(Base, IDMixin, TimestampMixin):
    """对话消息表"""

    __tablename__ = "chat_messages"

    session_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user, assistant, system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[dict | None] = None  # [{paper_id, title, link, snippet}]

    # Relationships
    session: Mapped["ChatSession"] = relationship("ChatSession", back_populates="messages")
