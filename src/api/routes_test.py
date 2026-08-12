"""Test routes for P0 validation — no API keys required."""

from fastapi import APIRouter
from loguru import logger

from src.services.content_cleaner import ContentCleaner
from src.services.article_store import ArticleStore

test_router = APIRouter(prefix="/api/v1/test")

cleaner = ContentCleaner()
store = ArticleStore()


@test_router.get("/ping")
async def ping() -> dict:
    """Simple health check."""
    return {"status": "ok", "service": "grill-me", "version": "0.1.0"}


@test_router.get("/fetch")
async def test_fetch(url: str) -> dict:
    """
    Test content fetching and cleaning from a URL.
    Usage: GET /api/v1/test/fetch?url=https://example.com/article
    """
    try:
        cleaned = await cleaner.clean_from_url(url)
        return {
            "success": True,
            "title": cleaned.title,
            "word_count": cleaned.word_count,
            "content_preview": cleaned.cleaned_content[:500],
        }
    except Exception as e:
        logger.error(f"Fetch test failed: {e}")
        return {"success": False, "error": str(e)}


@test_router.get("/stats")
async def test_stats() -> dict:
    """Show article store statistics."""
    return {
        "total_articles": await store.count(),
    }
