"""RSS 服务测试"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime, date

from app.services.rss_service import RSSService
from app.models import Feed, FetchLogStatus


@pytest.fixture
def mock_db():
    """Mock 数据库会话"""
    return Mock()


@pytest.fixture
def sample_feed():
    """示例订阅"""
    return Feed(
        id="123e4567-e89b-12d3-a456-426614174000",
        user_id="123e4567-e89b-12d3-a456-426614174001",
        name="Nature",
        url="https://www.nature.com/nature.rss",
        category="Science",
        is_active=True,
    )


class TestRSSService:
    """RSS 服务测试"""

    def test_is_url_safe_valid_url(self, mock_db, sample_feed):
        """测试安全的 URL"""
        service = RSSService(mock_db)
        assert service._is_url_safe("https://example.com/feed.xml") is True
        assert service._is_url_safe("http://example.com/rss") is True

    def test_is_url_safe_blocked_url(self, mock_db, sample_feed):
        """测试被阻止的 URL"""
        service = RSSService(mock_db)
        assert service._is_url_safe("http://localhost/feed") is False
        assert service._is_url_safe("http://127.0.0.1/feed") is False

    def test_is_url_safe_invalid_scheme(self, mock_db, sample_feed):
        """测试无效协议"""
        service = RSSService(mock_db)
        assert service._is_url_safe("file:///etc/passwd") is False
        assert service._is_url_safe("ftp://example.com/feed") is False

    def test_parse_entry_minimal(self, mock_db, sample_feed):
        """测试解析最小 entry"""
        service = RSSService(mock_db)
        entry = Mock()
        entry.title = "Test Paper"
        entry.link = "https://example.com/paper1"
        entry.authors = None
        entry.summary = None
        entry.published_parsed = None

        paper = service._parse_entry(entry, sample_feed.id, sample_feed.user_id)

        assert paper is not None
        assert paper["title"] == "Test Paper"
        assert paper["link"] == "https://example.com/paper1"
        assert paper["feed_id"] == sample_feed.id
        assert paper["user_id"] == sample_feed.user_id

    def test_parse_entry_full(self, mock_db, sample_feed):
        """测试解析完整 entry"""
        service = RSSService(mock_db)
        entry = Mock()
        entry.title = "Full Paper"
        entry.link = "https://example.com/paper2"
        entry.authors = [Mock(name="Author One"), Mock(name="Author Two")]
        entry.summary = "This is an abstract"
        entry.published_parsed = (2024, 1, 15, 0, 0, 0, 0, 0, 0)
        entry.tags = [Mock(term="AI"), Mock(term="ML")]
        entry.doi = "10.1000/example.doi"

        paper = service._parse_entry(entry, sample_feed.id, sample_feed.user_id)

        assert paper["title"] == "Full Paper"
        assert paper["authors"] == ["Author One", "Author Two"]
        assert paper["abstract"] == "This is an abstract"
        assert paper["published_date"] == date(2024, 1, 15)
        assert paper["keywords"] == ["AI", "ML"]
        assert paper["doi"] == "10.1000/example.doi"

    def test_parse_entry_invalid(self, mock_db, sample_feed):
        """测试解析无效 entry"""
        service = RSSService(mock_db)

        # 缺少标题
        entry1 = Mock()
        entry1.title = None
        entry1.link = "https://example.com"
        assert service._parse_entry(entry1, sample_feed.id, sample_feed.user_id) is None

        # 缺少链接
        entry2 = Mock()
        entry2.title = "Test"
        entry2.link = None
        assert service._parse_entry(entry2, sample_feed.id, sample_feed.user_id) is None
