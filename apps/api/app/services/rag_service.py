"""RAG (检索增强生成) 服务"""
import asyncio
from typing import Any

from sqlalchemy import func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Paper


class RAGService:
    """RAG 服务 - 负责向量检索和相关论文查找"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_similar_papers(
        self,
        query_embedding: list[float],
        user_id: str,
        limit: int = 5,
        threshold: float = 0.7,
        filters: dict[str, Any] | None = None,
    ) -> list[Paper]:
        """
        基于向量相似度搜索相关论文

        Args:
            query_embedding: 查询文本的嵌入向量
            user_id: 用户 ID
            limit: 返回结果数量
            threshold: 相似度阈值 (0-1)
            filters: 额外的过滤条件 {category, keywords, date_range, etc.}

        Returns:
            相关论文列表,按相似度排序
        """
        # 构建基础查询
        sql = text("""
            SELECT
                p.*,
                1 - (p.embedding <=> :embedding) as similarity
            FROM papers p
            WHERE p.user_id = :user_id
              AND p.embedding IS NOT NULL
              AND 1 - (p.embedding <=> :embedding) >= :threshold
        """)

        params = {
            "embedding": query_embedding,
            "user_id": user_id,
            "threshold": threshold,
        }

        # 添加过滤条件
        conditions = []
        if filters:
            if filters.get("category"):
                conditions.append("p.categories::jsonb ? :category")
                params["category"] = filters["category"]

            if filters.get("keywords"):
                for keyword in filters["keywords"]:
                    conditions.append("p.keywords::jsonb ? :keyword")
                    params["keyword"] = keyword

            if filters.get("published_after"):
                conditions.append("p.published_date >= :published_after")
                params["published_after"] = filters["published_after"]

            if filters.get("is_favorite") is not None:
                conditions.append("p.is_favorite = :is_favorite")
                params["is_favorite"] = filters["is_favorite"]

        if conditions:
            sql = sql.text + " AND " + " AND ".join(conditions)

        # 排序和限制
        sql = sql.text + " ORDER BY similarity DESC LIMIT :limit"
        params["limit"] = limit

        # 执行查询
        result = await self.db.execute(sql, params)
        rows = result.fetchall()

        # 转换为 Paper 对象
        papers = []
        for row in rows:
            paper = Paper(**row._asdict())
            # 添加相似度分数
            paper.similarity = row.similarity
            papers.append(paper)

        return papers

    async def search_fulltext(
        self,
        query: str,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[Paper], int]:
        """
        全文搜索 (基于 Postgres FTS)

        Args:
            query: 搜索查询
            user_id: 用户 ID
            limit: 返回结果数量
            offset: 偏移量
            filters: 过滤条件

        Returns:
            (论文列表, 总数)
        """
        # 构建全文搜索查询
        search_query = func.plainto_tsquery("english", query)

        # 基础查询
        from sqlalchemy import select, literal_column

        stmt = (
            select(Paper)
            .where(Paper.user_id == user_id)
            .where(
                func.to_tsvector("english", Paper.title).op("||")(func.to_tsvector("english", Paper.abstract))
                .op("@@")(search_query)
            )
        )

        # 添加过滤条件
        if filters:
            if filters.get("feed_id"):
                stmt = stmt.where(Paper.feed_id == filters["feed_id"])
            if filters.get("category"):
                stmt = stmt.where(Paper.categories.contains([filters["category"]]))
            if filters.get("is_read") is not None:
                stmt = stmt.where(Paper.is_read == filters["is_read"])
            if filters.get("is_favorite") is not None:
                stmt = stmt.where(Paper.is_favorite == filters["is_favorite"])

        # 排序
        stmt = stmt.order_by(Paper.published_date.desc())

        # 获取总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # 分页
        stmt = stmt.limit(limit).offset(offset)

        # 执行查询
        result = await self.db.execute(stmt)
        papers = result.scalars().all()

        return list(papers), total

    async def generate_query_embedding(self, query: str) -> list[float]:
        """
        为查询文本生成嵌入向量

        Args:
            query: 查询文本

        Returns:
            嵌入向量
        """
        # 这里应该调用嵌入模型 API
        # 为简单起见,我们假设用户配置了 OpenAI
        from app.services.ai_adapter import OpenAIAdapter

        adapter = OpenAIAdapter(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
        )

        embedding = await adapter.generate_embedding(query)
        return embedding
