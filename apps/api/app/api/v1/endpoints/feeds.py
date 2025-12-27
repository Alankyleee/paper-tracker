"""RSS 订阅源端点"""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DB
from app.models import Feed, Paper, FetchLog, FetchLogStatus
from app.schemas import Feed as FeedSchema, FeedCreate, FeedUpdate, FetchLogResponse
from app.worker.tasks import fetch_feed_task

router = APIRouter()


@router.get("", response_model=list[FeedSchema])
async def list_feeds(
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    active_only: bool = Query(False),
):
    """
    获取用户的 RSS 订阅列表

    - **skip**: 跳过条数
    - **limit**: 返回条数 (最大100)
    - **active_only**: 仅返回活跃订阅
    """
    stmt = select(Feed).where(Feed.user_id == current_user.id)

    if active_only:
        stmt = stmt.where(Feed.is_active == True)

    stmt = stmt.order_by(Feed.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(stmt)
    feeds = result.scalars().all()

    # 添加论文数量统计
    feed_list = []
    for feed in feeds:
        # 获取最近论文数量
        count_stmt = (
            select(func.count(Paper.id))
            .where(Paper.feed_id == feed.id)
        )
        count_result = await db.execute(count_stmt)
        papers_count = count_result.scalar() or 0

        feed_dict = {
            **FeedSchema.model_validate(feed).model_dump(),
            "recent_papers_count": papers_count,
        }
        feed_list.append(FeedSchema(**feed_dict))

    return feed_list


@router.post("", response_model=FeedSchema, status_code=status.HTTP_201_CREATED)
async def create_feed(
    feed_in: FeedCreate,
    current_user: CurrentUser,
    db: DB,
):
    """
    创建新的 RSS 订阅

    - **name**: 订阅源名称
    - **url**: RSS URL (必须是有效的 RSS/Atom feed)
    - **category**: 分类 (可选)
    - **fetch_interval_minutes**: 抓取间隔 (分钟,默认1440=每天)
    """
    # 检查 URL 是否已被该用户订阅
    stmt = select(Feed).where(
        Feed.url == str(feed_in.url),
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already subscribed to this feed",
        )

    # 创建订阅
    feed = Feed(
        user_id=current_user.id,
        name=feed_in.name,
        url=str(feed_in.url),
        category=feed_in.category,
        fetch_interval_minutes=feed_in.fetch_interval_minutes,
        is_active=True,
    )
    db.add(feed)
    await db.commit()
    await db.refresh(feed)

    return FeedSchema.model_validate(feed)


@router.get("/{feed_id}", response_model=FeedSchema)
async def get_feed(
    feed_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """获取订阅源详情"""
    stmt = select(Feed).where(
        Feed.id == feed_id,
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    feed = result.scalar_one_or_none()

    if not feed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feed not found",
        )

    # 获取论文数量
    count_stmt = select(func.count(Paper.id)).where(Paper.feed_id == feed.id)
    count_result = await db.execute(count_stmt)
    papers_count = count_result.scalar() or 0

    feed_dict = {
        **FeedSchema.model_validate(feed).model_dump(),
        "recent_papers_count": papers_count,
    }

    return FeedSchema(**feed_dict)


@router.put("/{feed_id}", response_model=FeedSchema)
async def update_feed(
    feed_id: str,
    feed_in: FeedUpdate,
    current_user: CurrentUser,
    db: DB,
):
    """更新订阅源"""
    stmt = select(Feed).where(
        Feed.id == feed_id,
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    feed = result.scalar_one_or_none()

    if not feed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feed not found",
        )

    # 更新字段
    update_data = feed_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(feed, field, value)

    await db.commit()
    await db.refresh(feed)

    return FeedSchema.model_validate(feed)


@router.delete("/{feed_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_feed(
    feed_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """删除订阅源 (会级联删除相关论文)"""
    stmt = select(Feed).where(
        Feed.id == feed_id,
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    feed = result.scalar_one_or_none()

    if not feed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feed not found",
        )

    await db.delete(feed)
    await db.commit()

    return None


@router.post("/{feed_id}/fetch", status_code=status.HTTP_202_ACCEPTED)
async def trigger_fetch(
    feed_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """
    手动触发 RSS 抓取

    返回任务 ID,可用于查询抓取状态
    """
    stmt = select(Feed).where(
        Feed.id == feed_id,
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    feed = result.scalar_one_or_none()

    if not feed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feed not found",
        )

    # 触发异步任务 (通过 Celery)
    # 注意: 需要确保 Celery worker 正在运行
    task = fetch_feed_task.delay(str(feed.id))

    return {
        "task_id": task.id,
        "status": "queued",
        "message": "Fetch task has been queued",
    }


@router.get("/{feed_id}/logs", response_model=list[FetchLogResponse])
async def get_feed_logs(
    feed_id: str,
    current_user: CurrentUser,
    db: DB,
    limit: int = Query(10, ge=1, le=100),
):
    """获取订阅源的抓取日志"""
    # 验证订阅所有权
    stmt = select(Feed).where(
        Feed.id == feed_id,
        Feed.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    feed = result.scalar_one_or_none()

    if not feed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feed not found",
        )

    # 获取日志
    stmt = (
        select(FetchLog)
        .where(FetchLog.feed_id == feed_id)
        .order_by(FetchLog.started_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    logs = result.scalars().all()

    return [FetchLogResponse.model_validate(log) for log in logs]
