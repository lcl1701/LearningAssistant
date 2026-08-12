"""RSS feed fetcher - pulls articles from configured RSS sources."""

import re
from datetime import datetime
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from loguru import logger

from src.models.article import Article, ArticleSource, ArticleStatus


class RssFetcher:
    """Fetch and parse RSS/Atom feeds to discover new articles."""

    def __init__(self) -> None:
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                follow_redirects=True,
                timeout=30,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                    "Accept": "application/rss+xml, application/xml, text/xml",
                },
            )
        return self._client

    async def fetch_feed(self, feed_url: str) -> list[dict]:
        """Fetch an RSS/Atom feed and return a list of article dicts."""
        client = await self._get_client()
        try:
            response = await client.get(feed_url)
            response.raise_for_status()
            return self._parse_rss(response.text)
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching RSS {feed_url}: {e}")
            return []
        except httpx.RequestError as e:
            logger.error(f"Request error fetching RSS {feed_url}: {e}")
            return []

    def _parse_rss(self, xml_content: str) -> list[dict]:
        """Parse RSS 2.0 or Atom XML into article dicts."""
        soup = BeautifulSoup(xml_content, "xml")
        articles = []

        # Try RSS 2.0 first
        items = soup.find_all("item")
        if items:
            for item in items:
                title = self._get_text(item, "title")
                link = self._get_text(item, "link")
                description = self._get_text(item, "description")
                pub_date = self._get_text(item, "pubDate")
                author = self._get_text(item, "author") or self._get_text(item, "dc_creator")

                if title and link:
                    articles.append({
                        "title": title.strip(),
                        "link": link.strip(),
                        "description": description.strip()[:500] if description else "",
                        "pub_date": pub_date.strip() if pub_date else None,
                        "author": author.strip() if author else "",
                    })
            return articles

        # Try Atom
        entries = soup.find_all("entry")
        if entries:
            for entry in entries:
                title_el = entry.find("title")
                link_el = entry.find("link")
                summary_el = entry.find("summary")
                published_el = entry.find("published") or entry.find("updated")
                author_el = entry.find("author")

                title = title_el.get_text(strip=True) if title_el else ""
                link = ""
                if link_el:
                    link = link_el.get("href", "")
                description = summary_el.get_text(strip=True) if summary_el else ""
                pub_date = published_el.get_text(strip=True) if published_el else ""
                author = author_el.get_text(strip=True) if author_el else ""

                if title and link:
                    articles.append({
                        "title": title,
                        "link": link,
                        "description": description[:500],
                        "pub_date": pub_date or None,
                        "author": author,
                    })
            return articles

        logger.warning(f"No items found in feed")
        return []

    @staticmethod
    def _get_text(soup_tag, tag_name: str) -> Optional[str]:
        """Get text content from a BeautifulSoup element."""
        el = soup_tag.find(tag_name)
        if el:
            return el.get_text()
        return None

    async def create_articles_from_feed(
        self,
        feed_url: str,
        store=None,
        existing_links: Optional[set] = None,
    ) -> list[Article]:
        """Fetch a feed and convert articles to Article objects."""
        items = await self.fetch_feed(feed_url)
        if existing_links is None:
            existing_links = set()

        articles = []
        for item in items:
            link = item["link"]
            if link in existing_links:
                logger.debug(f"Skipping duplicate: {link}")
                continue

            article = Article(
                title=item["title"],
                url=link,
                source=ArticleSource.RSS,
                raw_content=item.get("description", ""),
                author=item.get("author", ""),
                status=ArticleStatus.RAW,
                created_at=datetime.now(),
            )
            articles.append(article)

        return articles

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
