"""用户模型"""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models import Feed, Paper, AIProvider, ChatSession


class User(Base, IDMixin, TimestampMixin):
    """用户表"""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    feeds: Mapped[list["Feed"]] = relationship(
        "Feed", back_populates="user", cascade="all, delete-orphan"
    )
    papers: Mapped[list["Paper"]] = relationship(
        "Paper", back_populates="user", cascade="all, delete-orphan"
    )
    ai_providers: Mapped[list["AIProvider"]] = relationship(
        "AIProvider", back_populates="user", cascade="all, delete-orphan"
    )
    chat_sessions: Mapped[list["ChatSession"]] = relationship(
        "ChatSession", back_populates="user", cascade="all, delete-orphan"
    )
