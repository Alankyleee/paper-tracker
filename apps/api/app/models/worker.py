"""Worker 相关模型: 抓取日志、增强任务等"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IDMixin, TimestampMixin
import enum

if TYPE_CHECKING:
    from app.models import Feed, Paper


class FetchLogStatus(str, enum.Enum):
    """抓取日志状态"""
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"


class EnrichmentStatus(str, enum.Enum):
    """元数据增强状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    NOT_FOUND = "not_found"


class FetchLog(Base, IDMixin, TimestampMixin):
    """RSS 抓取日志表"""

    __tablename__ = "fetch_logs"

    feed_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    status: Mapped[FetchLogStatus] = mapped_column(String(20), nullable=False)
    papers_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    papers_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    feed: Mapped["Feed"] = relationship("Feed", back_populates="fetch_logs")


class EnrichmentTask(Base, IDMixin, TimestampMixin):
    """元数据增强任务表"""

    __tablename__ = "enrichment_tasks"

    paper_id: Mapped[uuid.UUID] = mapped_column(nullable=False, unique=True, index=True)
    doi: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[EnrichmentStatus] = mapped_column(String(20), default=EnrichmentStatus.PENDING, nullable=False, index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)

    # Relationships
    paper: Mapped["Paper"] = relationship("Paper", back_populates="enrichment_task")


class AISummary(Base, IDMixin, TimestampMixin):
    """AI 摘要表"""

    __tablename__ = "ai_summaries"

    paper_id: Mapped[uuid.UUID] = mapped_column(nullable=False, unique=True, index=True)
    summary: Mapped[dict] = None  # {key_points, methods, conclusions, innovations, limitations, reproducibility_notes}
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default="now()", nullable=False)

    # Relationships
    paper: Mapped["Paper"] = relationship("Paper", back_populates="ai_summary")
