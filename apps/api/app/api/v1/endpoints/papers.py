"""论文端点"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DB
from app.models import Paper
from app.schemas import (
    Paper as PaperSchema,
    PaperCreate,
    PaperUpdate,
    PaperListResponse,
)

router = APIRouter()


@router.get("", response_model=PaperListResponse)
async def list_papers(
    current_user: CurrentUser,
    db: DB,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    feed_id: str | None = Query(None),
    is_read: bool | None = Query(None),
    is_favorite: bool | None = Query(None),
    category: str | None = Query(None),
    search: str | None = Query(None),
):
    """
    获取论文列表 (支持筛选和搜索)

    - **page**: 页码
    - **size**: 每页数量
    - **feed_id**: 按订阅筛选
    - **is_read**: 已读状态
    - **is_favorite**: 收藏状态
    - **category**: 分类筛选
    - **search**: 全文搜索 (标题/摘要)
    """
    # 构建查询
    stmt = select(Paper).where(Paper.user_id == current_user.id)

    # 筛选条件
    if feed_id:
        stmt = stmt.where(Paper.feed_id == feed_id)
    if is_read is not None:
        stmt = stmt.where(Paper.is_read == is_read)
    if is_favorite is not None:
        stmt = stmt.where(Paper.is_favorite == is_favorite)
    if category:
        stmt = stmt.where(Paper.categories.contains([category]))

    # 全文搜索
    if search:
        search_pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                Paper.title.ilike(search_pattern),
                Paper.abstract.ilike(search_pattern),
            )
        )

    # 计算总数
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    # 分页和排序
    stmt = stmt.order_by(Paper.published_date.desc(), Paper.created_at.desc())
    stmt = stmt.offset((page - 1) * size).limit(size)

    result = await db.execute(stmt)
    papers = result.scalars().all()

    return PaperListResponse(
        items=[PaperSchema.model_validate(p) for p in papers],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.get("/{paper_id}", response_model=PaperSchema)
async def get_paper(
    paper_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """获取论文详情"""
    stmt = select(Paper).where(
        Paper.id == paper_id,
        Paper.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    return PaperSchema.model_validate(paper)


@router.post("", response_model=PaperSchema, status_code=status.HTTP_201_CREATED)
async def create_paper(
    paper_in: PaperCreate,
    current_user: CurrentUser,
    db: DB,
):
    """手动添加论文"""
    # TODO: 检查 DOI 去重
    # TODO: 如果提供 DOI,触发元数据增强

    paper = Paper(
        user_id=current_user.id,
        **paper_in.model_dump(exclude_unset=True),
    )
    db.add(paper)
    await db.commit()
    await db.refresh(paper)

    return PaperSchema.model_validate(paper)


@router.put("/{paper_id}", response_model=PaperSchema)
async def update_paper(
    paper_id: str,
    paper_in: PaperUpdate,
    current_user: CurrentUser,
    db: DB,
):
    """更新论文 (用户字段)"""
    stmt = select(Paper).where(
        Paper.id == paper_id,
        Paper.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    # 更新字段
    update_data = paper_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(paper, field, value)

    await db.commit()
    await db.refresh(paper)

    return PaperSchema.model_validate(paper)


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_paper(
    paper_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """删除论文"""
    stmt = select(Paper).where(
        Paper.id == paper_id,
        Paper.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    await db.delete(paper)
    await db.commit()

    return None


@router.post("/{paper_id}/summarize")
async def summarize_paper(
    paper_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """
    为论文生成 AI 摘要

    TODO: 实现摘要生成逻辑
    - 获取用户配置的默认 AI 模型
    - 调用 AI 生成结构化摘要
    - 保存到 ai_summaries 表
    """
    stmt = select(Paper).where(
        Paper.id == paper_id,
        Paper.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    # TODO: 实现实际的摘要生成
    return {
        "message": "Summarization feature is not yet implemented",
        "paper_id": paper_id,
    }
