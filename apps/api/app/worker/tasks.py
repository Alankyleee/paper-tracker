"""Celery 任务定义"""
from datetime import datetime

from celery import Celery, shared_task
from sqlalchemy import select

from app.core.database import SyncSessionLocal
from app.models import Feed, FetchLog, FetchLogStatus
from app.services.rss_service import RSSService

# 创建 Celery app
celery_app = Celery(
    "papers_rss_worker",
    broker="redis://localhost:6379/1",
    backend="redis://localhost:6379/2",
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
)


@shared_task(name="app.worker.tasks.fetch_feed_task")
def fetch_feed_task(feed_id: str):
    """
    抓取单个 RSS 订阅源

    Args:
        feed_id: 订阅源 ID
    """
    db = SyncSessionLocal()
    try:
        # 获取订阅
        stmt = select(Feed).where(Feed.id == feed_id)
        result = db.execute(stmt)
        feed = result.scalar_one_or_none()

        if not feed:
            return {"status": "error", "message": "Feed not found"}

        if not feed.is_active:
            return {"status": "skipped", "message": "Feed is inactive"}

        # 创建 RSS 服务
        rss_service = RSSService(db)

        # 记录开始时间
        started_at = datetime.utcnow()

        # 抓取 RSS
        papers, status, error = rss_service.fetch_feed(feed)

        # 保存论文
        if status == FetchLogStatus.SUCCESS:
            new_count, duplicate_count = await rss_service.save_papers(papers, feed.id)
        else:
            new_count = 0
            duplicate_count = 0

        # 记录日志
        completed_at = datetime.utcnow()
        await rss_service.log_fetch(
            feed_id=feed.id,
            status=status,
            papers_fetched=len(papers),
            papers_new=new_count,
            error_message=error,
            started_at=started_at,
            completed_at=completed_at,
        )

        # 更新订阅的最后抓取时间
        feed.last_fetched_at = completed_at
        if error:
            feed.last_error = error
        db.commit()

        return {
            "status": status.value,
            "papers_fetched": len(papers),
            "papers_new": new_count,
            "error": error,
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@shared_task(name="app.worker.tasks.fetch_all_feeds")
def fetch_all_feeds():
    """
    抓取所有活跃的 RSS 订阅源

    这个任务应该由 Celery Beat 定期调度
    """
    db = SyncSessionLocal()
    try:
        # 获取所有活跃订阅
        stmt = select(Feed).where(Feed.is_active == True)
        result = db.execute(stmt)
        feeds = result.scalars().all()

        # 触发每个订阅的抓取任务
        for feed in feeds:
            fetch_feed_task.delay(str(feed.id))

        return {
            "status": "triggered",
            "count": len(feeds),
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        db.close()
