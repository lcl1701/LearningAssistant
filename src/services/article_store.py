"""Article storage service — manages article persistence."""

import hashlib
from datetime import datetime
from typing import Optional

from loguru import logger

from src.models.article import Article, ArticleStatus


class ArticleStore:
    """In-memory article store — will be replaced with PostgreSQL."""

    def __init__(self) -> None:
        self._articles: dict[str, Article] = {}
        self._counter: int = 0

    async def save(self, article: Article) -> str:
        """Save an article and return its ID."""
        if not article.id:
            self._counter += 1
            article.id = f"art_{self._counter:06d}"
        # Compute content hash for dedup
        if article.raw_content:
            article.content_hash = hashlib.md5(article.raw_content.encode()).hexdigest()
        self._articles[article.id] = article
        logger.debug(f"Saved article {article.id}: {article.title[:50]}")
        return article.id

    async def get(self, article_id: str) -> Optional[Article]:
        """Get an article by ID."""
        return self._articles.get(article_id)

    async def update_status(self, article_id: str, status: ArticleStatus, error: str = "") -> bool:
        """Update article processing status."""
        article = self._articles.get(article_id)
        if not article:
            logger.warning(f"Article {article_id} not found for status update")
            return False
        article.status = status
        if error:
            article.error_message = error
        if status in (ArticleStatus.COMPLETED, ArticleStatus.FAILED):
            article.processed_at = datetime.now()
        return True

    async def search_by_tags(self, tags: list[str]) -> list[Article]:
        """Find articles matching any of the given tags."""
        results: list[Article] = []
        for article in self._articles.values():
            if any(tag in article.tags for tag in tags):
                results.append(article)
        return results

    async def get_all(self, limit: int = 50, offset: int = 0) -> list[Article]:
        """Get all articles with pagination."""
        articles = list(self._articles.values())
        articles.sort(key=lambda a: a.created_at, reverse=True)
        return articles[offset:offset + limit]

    async def count(self) -> int:
        """Get total article count."""
        return len(self._articles)

    async def find_duplicates(self, content_hash: str) -> list[Article]:
        """Find articles with the same content hash (simple dedup)."""
        return [
            a for a in self._articles.values()
            if hasattr(a, "content_hash") and a.content_hash == content_hash
        ]

    async def get_links(self) -> set[str]:
        """Get all article URLs for dedup checking."""
        return {a.url for a in self._articles.values()}
