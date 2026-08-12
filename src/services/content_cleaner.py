"""Content cleaning service — extracts readable article content from HTML."""

import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from loguru import logger
from readability import Document

from src.config.settings import settings
from src.models.article import ArticleSource, CleanedArticle


class ContentCleaner:
    """Clean and extract article content from raw HTML or URL."""

    def __init__(self) -> None:
        self.http_client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self.http_client is None:
            self.http_client = httpx.AsyncClient(
                follow_redirects=True,
                timeout=settings.app_request_timeout,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                },
            )
        return self.http_client

    async def fetch_html(self, url: str) -> str:
        """Fetch HTML content from a URL."""
        client = await self._get_client()
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching {url}: {e}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Request error fetching {url}: {e}")
            raise

    def extract_with_readability(self, html: str, url: str) -> tuple[str, str]:
        """Extract main content using readability-lxml."""
        doc = Document(html)
        title = doc.title()
        content_html = doc.summary()
        
        # Convert HTML to plain text with basic structure
        soup = BeautifulSoup(content_html, "lxml")
        
        # Remove unwanted elements
        for tag in soup.find_all(["script", "style", "nav", "footer", "aside"]):
            tag.decompose()
        
        # Extract text with paragraph preservation
        text_parts: list[str] = []
        for element in soup.find_all(["p", "h1", "h2", "h3", "h4", "li", "blockquote"]):
            text = element.get_text(strip=True)
            if text and len(text) > 10:  # Filter out very short fragments
                text_parts.append(text)
        
        cleaned_text = "\n\n".join(text_parts)
        return title, cleaned_text

    def clean_text(self, raw_text: str) -> str:
        """Basic text cleaning."""
        # Remove excessive whitespace
        text = re.sub(r"\n{3,}", "\n\n", raw_text)
        text = re.sub(r" {2,}", " ", text)
        # Remove common ad patterns
        text = re.sub(r"(?i)(广告|推广|赞助).*?\n", "", text)
        return text.strip()

    async def clean_from_url(self, url: str, source: ArticleSource = ArticleSource.MANUAL) -> CleanedArticle:
        """Full pipeline: fetch URL → extract readability → clean."""
        html = await self.fetch_html(url)
        title, raw_content = self.extract_with_readability(html, url)
        cleaned = self.clean_text(raw_content)
        
        return CleanedArticle(
            article_id="",  # Will be assigned by store
            title=title or "无标题",
            cleaned_content=cleaned,
            word_count=len(cleaned),
            source=source,
            original_url=url,
        )

    async def clean_from_html(self, html: str, url: str = "", source: ArticleSource = ArticleSource.MANUAL) -> CleanedArticle:
        """Clean from raw HTML directly (for content already fetched)."""
        title, raw_content = self.extract_with_readability(html, url)
        cleaned = self.clean_text(raw_content)
        
        return CleanedArticle(
            article_id="",
            title=title or "无标题",
            cleaned_content=cleaned,
            word_count=len(cleaned),
            source=source,
            original_url=url,
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        if self.http_client:
            await self.http_client.aclose()
            self.http_client = None
