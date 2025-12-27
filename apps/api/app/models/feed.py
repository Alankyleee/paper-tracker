"""RSS 订阅源模型"""
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models import User, Paper, FetchLog


class Feed(Base, IDMixin, TimestampMixin):
    """RSS 订阅源表"""

    __tablename__ = "feeds"

    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    category: Mapped[str | None] = mapped_column(String(255))
    fetch_interval_minutes: Mapped[int] = mapped_column(Integer, default=1440, nullable=False)  # 24 hours
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="feeds")
    papers: Mapped[list["Paper"]] = relationship(
        "Paper", back_populates="feed", cascade="all, delete-orphan"
    )
    fetch_logs: Mapped[list["FetchLog"]] = relationship(
        "FetchLog", back_populates="feed", cascade="all, delete-orphan"
    )
