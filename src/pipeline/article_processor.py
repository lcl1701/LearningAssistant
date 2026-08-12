"""Article processor — orchestrates the full processing pipeline."""

import asyncio
from datetime import datetime

from loguru import logger

from src.models.article import Article, ArticleSource, ArticleStatus
from src.models.knowledge_card import KnowledgeCardCreate
from src.models.llm import SummaryOutput
from src.services.article_store import ArticleStore
from src.services.content_cleaner import ContentCleaner
from src.services.feishu_client import FeishuClient
from src.services.llm_service import LLMService

from .dedup_engine import DedupEngine


class ArticleProcessor:
    """
    Orchestrates the full article processing pipeline.
    Flow: receive -> clean -> summarize -> dedup -> store -> notify
    """

    def __init__(
        self,
        cleaner: ContentCleaner,
        llm: LLMService,
        feishu: FeishuClient,
        store: ArticleStore,
        dedup: DedupEngine,
    ) -> None:
        self.cleaner = cleaner
        self.llm = llm
        self.feishu = feishu
        self.store = store
        self.dedup = dedup

    async def process_fast(
        self, url: str, chat_id: str, source: ArticleSource = ArticleSource.MANUAL
    ) -> str:
        """
        Stage 1: Fast processing - fetch, quick summary, return instant feedback.
        Called when user forwards an article to the bot.
        """
        cleaned = await self.cleaner.clean_from_url(url, source)

        article = Article(
            title=cleaned.title,
            url=url,
            source=source,
            raw_content=cleaned.cleaned_content,
            status=ArticleStatus.CLEANED,
            word_count=cleaned.word_count,
        )
        article_id = await self.store.save(article)
        cleaned.article_id = article_id

        quick_summary = await self.llm.generate_summary(
            cleaned.cleaned_content[:3000], title=cleaned.title
        )

        card = self._build_instant_card(cleaned, quick_summary)
        await self.feishu.send_card_message(chat_id, card)

        asyncio.create_task(self._process_full(article_id, chat_id))
        return article_id

    async def _process_full(self, article_id: str, chat_id: str) -> None:
        """Stage 2: Full processing - runs async after fast summary."""
        try:
            article = await self.store.get(article_id)
            if not article:
                logger.error(f"Article {article_id} not found")
                return

            await self.store.update_status(article_id, ArticleStatus.PROCESSING)

            content = article.raw_content
            output = await self.llm.generate_summary(content, title=article.title)

            article.tags = output.tags
            article.status = ArticleStatus.COMPLETED
            article.processed_at = datetime.now()
            await self.store.save(article)
            # Keep the dedup index fresh for future similarity checks
            await self.dedup.update_index(article)

            similar = await self.dedup.find_similar(content, article_id)

            card = KnowledgeCardCreate(
                article_id=article_id,
                title=article.title,
                url=article.url,
                source=article.source.value,
                summary=output.summary,
                key_points=output.key_points,
                tags=output.tags,
                action_items=output.action_items,
                markmap_markdown=output.markmap_markdown,
                golden_quotes=output.golden_quotes,
                related_articles=[
                    {"id": a.id, "title": a.title, "score": s} for a, s in similar
                ],
            )

            doc_token = await self.feishu.create_document(
                title=article.title,
                content_block=card.model_dump(),
            )

            await self._send_completion_notification(chat_id, article.title, output)
            logger.info(f"Article {article_id} fully processed")

        except Exception as e:
            logger.error(f"Full processing failed for {article_id}: {e}")
            await self.store.update_status(article_id, ArticleStatus.FAILED, str(e))
            await self.feishu.send_text_message(
                chat_id, f"文章《{article.title}》处理失败：{str(e)[:100]}"
            )

    def _build_instant_card(self, cleaned: "CleanedArticle", summary: SummaryOutput) -> dict:
        """Build instant feedback card message."""
        rating = self._estimate_rating(summary)
        return {
            "header": {
                "title": {"tag": "plain_text", "content": f"已收到《{cleaned.title[:30]}》"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": f"**速读摘要**\n{summary.summary[:200]}",
                },
                {
                    "tag": "markdown",
                    "content": f"**评分：{'⭐' * rating} ({rating}/5)**\n{summary.key_points[0] if summary.key_points else ''}",
                },
                {
                    "tag": "markdown",
                    "content": f"字数：{cleaned.word_count}字 | {', '.join(summary.tags[:3])}",
                },
                {
                    "tag": "note",
                    "elements": [
                        {"tag": "plain_text", "content": "完整知识卡片正在生成中，预计2分钟..."}
                    ],
                },
            ],
        }

    async def _send_completion_notification(self, chat_id: str, title: str, output: SummaryOutput) -> None:
        """Send completion notification with full summary card."""
        try:
            card = {
                "header": {
                    "title": {"tag": "plain_text", "content": f"✅ 《{title[:30]}》知识卡片已生成"},
                    "template": "green",
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": f"**摘要**\n{output.summary[:500]}",
                    },
                    {"tag": "hr"},
                    {
                        "tag": "markdown",
                        "content": "**核心观点：**\n" + "\n".join(
                            f"{i+1}. {kp[:80]}" for i, kp in enumerate(output.key_points[:5])
                        ),
                    },
                    {"tag": "hr"},
                    {
                        "tag": "markdown",
                        "content": f"**标签：** {', '.join(output.tags[:5])}",
                    },
                ],
            }
            await self.feishu.send_card_message(chat_id, card)
        except Exception as e:
            logger.error(f"Failed to send completion notification: {e}")

    def _estimate_rating(self, summary: SummaryOutput) -> int:
        """Estimate article quality rating."""
        score = 3
        if len(summary.key_points) >= 5:
            score += 1
        if summary.action_items:
            score += 1
        return min(score, 5)
