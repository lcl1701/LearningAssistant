"""Tests for ArticleStore service."""

import pytest
from datetime import datetime

from src.models.article import Article, ArticleStatus, ArticleSource
from src.services.article_store import ArticleStore


@pytest.fixture
def store():
    return ArticleStore()


class TestSave:
    """Tests for save method."""

    @pytest.mark.asyncio
    async def test_save_generates_id(self, store):
        article = Article(title="Test", url="http://example.com")
        article_id = await store.save(article)
        assert article_id.startswith("art_")
        assert article.id == article_id

    @pytest.mark.asyncio
    async def test_save_returns_consistent_id(self, store):
        article = Article(title="Test", url="http://example.com")
        id1 = await store.save(article)
        id2 = await store.save(article)
        assert id1 == id2

    @pytest.mark.asyncio
    async def test_save_preserves_title(self, store):
        article = Article(title="My Article", url="http://example.com")
        await store.save(article)
        stored = await store.get(article.id)
        assert stored is not None
        assert stored.title == "My Article"


class TestUpdateStatus:
    """Tests for update_status method."""

    @pytest.mark.asyncio
    async def test_update_status_completed(self, store):
        article = Article(title="Test", url="http://example.com")
        await store.save(article)
        result = await store.update_status(article.id, ArticleStatus.COMPLETED)
        assert result is True
        stored = await store.get(article.id)
        assert stored.status == ArticleStatus.COMPLETED
        assert stored.processed_at is not None

    @pytest.mark.asyncio
    async def test_update_status_error_message(self, store):
        article = Article(title="Test", url="http://example.com")
        await store.save(article)
        await store.update_status(article.id, ArticleStatus.FAILED, error="Connection timeout")
        stored = await store.get(article.id)
        assert stored.error_message == "Connection timeout"

    @pytest.mark.asyncio
    async def test_update_status_nonexistent(self, store):
        result = await store.update_status("art_999999", ArticleStatus.COMPLETED)
        assert result is False


class TestGetAll:
    """Tests for get_all method."""

    @pytest.mark.asyncio
    async def test_get_all_empty(self, store):
        articles = await store.get_all()
        assert articles == []

    @pytest.mark.asyncio
    async def test_get_all_returns_sorted(self, store):
        a1 = Article(title="First", url="http://a.com", created_at=datetime(2024, 1, 1))
        a2 = Article(title="Second", url="http://b.com", created_at=datetime(2024, 1, 2))
        a3 = Article(title="Third", url="http://c.com", created_at=datetime(2024, 1, 3))
        await store.save(a1)
        await store.save(a2)
        await store.save(a3)
        articles = await store.get_all()
        assert len(articles) == 3
        # Should be sorted by created_at descending
        assert articles[0].created_at >= articles[1].created_at
        assert articles[1].created_at >= articles[2].created_at

    @pytest.mark.asyncio
    async def test_get_all_pagination(self, store):
        for i in range(5):
            await store.save(Article(title=f"Article {i}", url=f"http://test{i}.com"))
        page1 = await store.get_all(limit=2, offset=0)
        page2 = await store.get_all(limit=2, offset=2)
        assert len(page1) == 2
        assert len(page2) == 2


class TestCount:
    """Tests for count method."""

    @pytest.mark.asyncio
    async def test_count_empty(self, store):
        assert await store.count() == 0

    @pytest.mark.asyncio
    async def test_count_after_saves(self, store):
        await store.save(Article(title="A", url="http://a.com"))
        await store.save(Article(title="B", url="http://b.com"))
        assert await store.count() == 2
