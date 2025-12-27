"""RSS 解析服务"""
import asyncio
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import feedparser
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Feed, FetchLog, FetchLogStatus, Paper


class RSSService:
    """RSS 解析和抓取服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def fetch_feed(
        self,
        feed: Feed,
    ) -> tuple[list[dict[str, Any]], FetchLogStatus, str | None]:
        """
        抓取单个 RSS 订阅源

        Args:
            feed: Feed 对象

        Returns:
            (papers列表, 状态, 错误信息)
        """
        # SSRF 防护: 验证 URL
        if not self._is_url_safe(feed.url):
            return [], FetchLogStatus.FAILED, "URL is blocked by SSRF protection"

        try:
            # 使用 httpx 异步抓取
            async with httpx.AsyncClient(timeout=settings.RSS_FETCH_TIMEOUT) as client:
                response = await client.get(feed.url)
                response.raise_for_status()

            # 解析 RSS
            parsed = feedparser.parse(response.content)

            if parsed.bozo:
                # RSS 解析错误
                return [], FetchLogStatus.FAILED, f"RSS parsing error: {parsed.bozo_exception}"

            # 提取论文
            papers = []
            for entry in parsed.entries:
                paper = self._parse_entry(entry, feed.id, feed.user_id)
                if paper:
                    papers.append(paper)

            return papers, FetchLogStatus.SUCCESS, None

        except httpx.HTTPError as e:
            return [], FetchLogStatus.FAILED, f"HTTP error: {str(e)}"
        except Exception as e:
            return [], FetchLogStatus.FAILED, f"Unexpected error: {str(e)}"

    def _parse_entry(self, entry: Any, feed_id: str, user_id: str) -> dict[str, Any] | None:
        """
        解析单条 RSS entry

        Args:
            entry: feedparser entry
            feed_id: 订阅源 ID
            user_id: 用户 ID

        Returns:
            论文字典
        """
        # 基础字段
        title = entry.get("title") or entry.get("title", "")
        link = entry.get("link") or entry.get("id", "")

        if not title or not link:
            return None

        # 作者
        authors = []
        if "authors" in entry:
            authors = [author.get("name", "") for author in entry.authors if author.get("name")]
        elif "author" in entry:
            authors = [entry.author]

        # 摘要
        abstract = entry.get("summary") or entry.get("description", "")

        # 发布日期
        published_date = None
        if "published_parsed" in entry and entry.published_parsed:
            published_date = datetime(*entry.published_parsed[:6]).date()
        elif "updated_parsed" in entry and entry.updated_parsed:
            published_date = datetime(*entry.updated_parsed[:6]).date()

        # DOI (可能在 link 或其他字段中)
        doi = None
        if "doi" in entry:
            doi = entry.doi
        elif "dc_identifier" in entry:
            doi = entry.dc_identifier
        else:
            # 尝试从 link 中提取 DOI
            if "doi.org/" in link:
                doi = link.split("doi.org/")[-1]

        # 关键词/分类
        keywords = []
        if "tags" in entry:
            keywords = [tag.get("term", "") for tag in entry.tags if tag.get("term")]

        categories = []
        if "category" in entry:
            categories = [entry.category]

        # 构建 paper dict
        paper = {
            "feed_id": feed_id,
            "user_id": user_id,
            "title": title,
            "link": link,
            "authors": authors,
            "abstract": abstract,
            "published_date": published_date,
            "doi": doi,
            "keywords": keywords,
            "categories": categories,
        }

        return paper

    def _is_url_safe(self, url: str) -> bool:
        """
        SSRF 防护: 检查 URL 是否安全

        Args:
            url: 要检查的 URL

        Returns:
            True 如果安全
        """
        try:
            parsed = urlparse(url)

            # 只允许 http/https
            if parsed.scheme not in ("http", "https"):
                return False

            # TODO: 检查是否在内网 IP 段 (需要 DNS 解析,可能较慢)
            # 这里简化为检查 hostname
            hostname = parsed.hostname or ""

            # 阻止 localhost 和本地域名
            blocked_hosts = ["localhost", "127.0.0.1", "0.0.0.0", "[::1]"]
            if any(hostname == blocked or hostname.endswith("." + blocked) for blocked in blocked_hosts):
                return False

            return True

        except Exception:
            return False

    async def save_papers(
        self,
        papers: list[dict[str, Any]],
        feed_id: str,
    ) -> tuple[int, int]:
        """
        保存论文到数据库 (去重)

        Args:
            papers: 论文列表
            feed_id: 订阅源 ID

        Returns:
            (新增数量, 重复数量)
        """
        new_count = 0
        duplicate_count = 0

        for paper_data in papers:
            # 检查 DOI 去重
            if paper_data.get("doi"):
                existing = await self.db.execute(
                    select(Paper).where(
                        Paper.doi == paper_data["doi"],
                        Paper.user_id == paper_data["user_id"],
                    )
                )
                if existing.scalar_one_or_none():
                    duplicate_count += 1
                    continue

            # 检查 link 去重
            existing = await self.db.execute(
                select(Paper).where(
                    Paper.link == paper_data["link"],
                    Paper.user_id == paper_data["user_id"],
                )
            )
            if existing.scalar_one_or_none():
                duplicate_count += 1
                continue

            # 创建新论文
            paper = Paper(**paper_data)
            self.db.add(paper)
            new_count += 1

        await self.db.commit()
        return new_count, duplicate_count

    async def log_fetch(
        self,
        feed_id: str,
        status: FetchLogStatus,
        papers_fetched: int,
        papers_new: int,
        error_message: str | None = None,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
    ):
        """
        记录抓取日志

        Args:
            feed_id: 订阅源 ID
            status: 状态
            papers_fetched: 抓取的论文数
            papers_new: 新增的论文数
            error_message: 错误信息
            started_at: 开始时间
            completed_at: 完成时间
        """
        log = FetchLog(
            feed_id=feed_id,
            status=status,
            papers_fetched=papers_fetched,
            papers_new=papers_new,
            error_message=error_message,
            started_at=started_at or datetime.utcnow(),
            completed_at=completed_at or datetime.utcnow(),
        )
        self.db.add(log)
        await self.db.commit()
