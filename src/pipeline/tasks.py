"""Celery tasks for async processing."""

import asyncio

from loguru import logger

from src.celery_app import celery_app
from src.config.settings import settings
from src.models.article import ArticleSource
from src.pipeline import RssFetcher
from src.pipeline.article_processor import ArticleProcessor
from src.pipeline.dedup_engine import DedupEngine
from src.pipeline.weekly_review import WeeklyReviewGenerator
from src.services.article_store import ArticleStore
from src.services.content_cleaner import ContentCleaner
from src.services.feishu_client import FeishuClient
from src.services.llm_service import LLMService


def _get_processor():
    """Lazy-create processor instance for Celery tasks."""
    return ArticleProcessor(
        cleaner=ContentCleaner(),
        llm=LLMService(),
        feishu=FeishuClient(),
        store=ArticleStore(),
        dedup=DedupEngine(),
    )


@celery_app.task(bind=True, max_retries=3)
def process_article(self, url: str, source: str = "manual") -> str:
    """Process an article: fetch, clean, summarize, store (Celery task)."""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        proc = _get_processor()
        try:
            article_id = loop.run_until_complete(
                proc.process_fast(
                    url=url,
                    chat_id="celery_task",
                    source=ArticleSource(source)
                    if source in [s.value for s in ArticleSource]
                    else ArticleSource.MANUAL,
                )
            )
        finally:
            loop.close()
        logger.info(f"Celery task processed article {article_id}: {url}")
        return article_id
    except Exception as exc:
        logger.error(f"Celery task failed for {url}: {exc}")
        raise self.retry(exc=exc, countdown=60)


@celery_app.task
def generate_weekly_review() -> dict:
    """Generate weekly review via Celery beat and send it to Feishu.

    Sends the formatted weekly card to chats listed in RSS_NOTIFY_CHAT_IDS
    (same chat list used for proactive notifications). Returns the report.
    """
    notify_chats = [
        c.strip()
        for c in settings.rss_notify_chat_ids.split(",")
        if c.strip()
    ]
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        store = ArticleStore()
        gen = WeeklyReviewGenerator()
        try:
            articles = loop.run_until_complete(store.get_all(limit=50))
            report = loop.run_until_complete(gen.generate_report(articles))

            # P1: actually push the weekly card to configured Feishu chats
            if notify_chats:
                feishu = FeishuClient()
                card = loop.run_until_complete(gen.format_weekly_card(report))
                for chat_id in notify_chats:
                    ok = loop.run_until_complete(
                        feishu.send_card_message(chat_id=chat_id, card=card)
                    )
                    logger.info(f"Weekly card sent to {chat_id}: {ok}")
        finally:
            loop.close()
        logger.info(f"Weekly review generated: {report['stats']}")
        return report
    except Exception as e:
        logger.error(f"Weekly review generation failed: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(bind=True, max_retries=2)
def pull_rss_feeds(self) -> dict:
    """Pull new articles from configured RSS feeds.

    Pipeline: fetch configured feeds -> skip existing links -> save to store ->
    trigger full processing pipeline. Runs every hour via Celery beat.
    """
    feed_urls = [u.strip() for u in settings.rss_feed_urls.split(",") if u.strip()]
    if not feed_urls:
        logger.info("No RSS_FEED_URLS configured; nothing to pull")
        return {"status": "ok", "pulled": 0, "message": "no feeds configured"}

    notify_chat_ids = [
        c.strip() for c in settings.rss_notify_chat_ids.split(",") if c.strip()
    ]
    fallback_chat = notify_chat_ids[0] if notify_chat_ids else "rss_pipeline"

    async def _run() -> dict:
        store = ArticleStore()
        clean = ContentCleaner()
        llm = LLMService()
        feishu = FeishuClient()
        dedup = DedupEngine()
        proc = ArticleProcessor(
            cleaner=clean, llm=llm, feishu=feishu, store=store, dedup=dedup
        )
        fetcher = RssFetcher()

        existing_links = await store.get_links()
        new_count = 0
        try:
            for feed_url in feed_urls:
                try:
                    articles = await fetcher.create_articles_from_feed(
                        feed_url=feed_url,
                        store=store,
                        existing_links=existing_links,
                    )
                except Exception as e:
                    logger.error(f"RSS fetch failed for {feed_url}: {e}")
                    continue

                for article in articles:
                    try:
                        await store.save(article)
                        existing_links.add(article.url)
                        new_count += 1
                        # Trigger the full processing pipeline (fetch + LLM)
                        await proc.process_fast(
                            url=article.url,
                            chat_id=fallback_chat,
                            source=ArticleSource.RSS,
                        )
                    except Exception as e:
                        logger.error(f"RSS article processing failed {article.url}: {e}")

            logger.info(f"RSS pull finished: {new_count} new article(s)")
            return {"status": "ok", "pulled": new_count, "message": f"pulled {new_count}"}
        finally:
            await fetcher.close()

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(_run())
            return result
        finally:
            loop.close()
    except Exception as exc:
        logger.error(f"RSS pull failed: {exc}")
        raise self.retry(exc=exc, countdown=60)
