"""论文模型"""
import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Date, DateTime, Float, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models import User, Feed, EnrichmentTask, AISummary


class Paper(Base, IDMixin, TimestampMixin):
    """论文表"""

    __tablename__ = "papers"

    # 基本信息
    feed_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(1024), nullable=False)
    link: Mapped[str] = mapped_column(String(2048), nullable=False)
    authors: Mapped[dict | None] = mapped_column(JSONB)  # ["Author One", "Author Two"]
    abstract: Mapped[str | None] = mapped_column(Text)
    published_date: Mapped[date | None] = mapped_column(Date, index=True)
    doi: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)

    # 元数据
    keywords: Mapped[dict | None] = mapped_column(JSONB)  # ["AI", "ML"]
    categories: Mapped[dict | None] = mapped_column(JSONB)  # ["CS", "AI"]
    journal_name: Mapped[str | None] = mapped_column(String(255))
    journal_volume: Mapped[str | None] = mapped_column(String(100))
    journal_issue: Mapped[str | None] = mapped_column(String(100))
    pages: Mapped[str | None] = mapped_column(String(100))

    # 元数据增强标记
    metadata_enhanced: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_enriched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 向量嵌入 (用于 RAG)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1536), nullable=True)

    # 用户交互
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    user_notes: Mapped[str | None] = mapped_column(Text)
    user_tags: Mapped[dict | None] = mapped_column(JSONB)  # 用户自定义标签

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="papers")
    feed: Mapped["Feed | None"] = relationship("Feed", back_populates="papers")
    enrichment_task: Mapped["EnrichmentTask | None"] = relationship(
        "EnrichmentTask", back_populates="paper", uselist=False, cascade="all, delete-orphan"
    )
    ai_summary: Mapped["AISummary | None"] = relationship(
        "AISummary", back_populates="paper", uselist=False, cascade="all, delete-orphan"
    )
