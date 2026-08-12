"""FastAPI routes — webhook handler for Feishu events."""

import json
import re
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Request
from loguru import logger

from src.models.article import ArticleSource
from src.pipeline.article_processor import ArticleProcessor
from src.pipeline.dedup_engine import DedupEngine
from src.pipeline.weekly_review import WeeklyReviewGenerator
from src.services.article_store import ArticleStore
from src.services.content_cleaner import ContentCleaner
from src.services.feishu_client import FeishuClient
from src.services.llm_service import LLMService

router = APIRouter(prefix="/api/v1")

# Lazy-init services
feishu_client = FeishuClient()
article_store = ArticleStore()
content_cleaner = ContentCleaner()
llm_service = LLMService()
dedup_engine = DedupEngine()
weekly_review = WeeklyReviewGenerator()
article_processor = ArticleProcessor(
    cleaner=content_cleaner,
    llm=llm_service,
    feishu=feishu_client,
    store=article_store,
    dedup=dedup_engine,
)


# --- URL extraction helper ---

_URL_PATTERN = re.compile(
    r'https?://[a-zA-Z0-9\-._~:/?#\[\]@!$&\'()*+,;=%]+'
)


def _extract_urls(text: str) -> list[str]:
    """Extract all URLs from a text string."""
    return _URL_PATTERN.findall(text)


def _extract_share_url(content: str, share_type: str) -> str:
    """Extract the shared link/URL from a Feishu share card message.

    Feishu share messages put the URL in their JSON content:
      - share_chat:  {"share_type": "chat", "chat_id": "...", "share_id": "..."}
                    or a link-driven share with a "url" field
      - share_user:  {"share_type": "user", "share_user": "...", "share_id": "..."}
    """
    try:
        data = json.loads(content or "{}")
    except (json.JSONDecodeError, TypeError):
        return ""

    # 1) Direct URL field (some clients include it)
    for key in ("url", "link", "share_url", "source_url"):
        val = data.get(key) or ""
        if _URL_PATTERN.fullmatch(val):
            if "feishu.cn" not in val and "larksuite.com" not in val:
                return val

    # 2) Nested search for any http(s) URL in the payload
    haystack = json.dumps(data, ensure_ascii=False)
    urls = _URL_PATTERN.findall(haystack)
    # Filter out Feishu's own domain which carries no article ORIGIN
    for u in urls:
        if "feishu.cn" in u or "larksuite.com" in u:
            continue
        return u
    return ""


@router.post("/webhook/feishu")
@router.get("/webhook/feishu")
async def feishu_webhook(request: Request) -> dict:
    """
    Receive Feishu event callbacks (messages, URL verification, etc.).

    Feishu Open Platform sends:
      - URL verification challenge on first config
      - im.message.receive_v1 when user sends message
    """
    body = await request.json()

    # --- Feishu URL verification challenge ---
    if "challenge" in body:
        logger.info("Received Feishu URL verification challenge")
        return {"challenge": body["challenge"]}

    # --- Event callback ---
    header = body.get("header", {})
    event_type = header.get("event_type", "unknown")
    logger.info(f"Received Feishu event: {event_type}")

    if event_type == "im.message.receive_v1":
        event_body = body.get("event", {})
        message = event_body.get("message", {})
        sender = event_body.get("sender", {})

        msg_type = message.get("message_type", "")
        chat_id = event_body.get("message", {}).get("chat_id", "")

        logger.info(f"Message from {sender.get('sender_id', {}).get('open_id', '')}: "
                    f"type={msg_type}, chat_id={chat_id}")

        if msg_type == "text":
            text_content = message.get("content", "{}")
            try:
                text_data = json.loads(text_content)
                user_text = text_data.get("text", "").strip()
            except (json.JSONDecodeError, KeyError):
                user_text = text_content

            # Handle /start or help command
            if user_text in ("/start", "帮助", "help"):
                await feishu_client.send_text_message(
                    chat_id=chat_id,
                    text="你好！我是学习助手 🤖\n\n"
                         "📌 **我能做什么？**\n"
                         "• 转发文章链接给我，我会自动生成摘要+知识卡片\n"
                         "• 发送 /weekly 查看本周待办\n"
                         "• 发送 /list 查看最近文章\n\n"
                         "🚀 **快速开始**\n"
                         "直接发送一篇文章链接（公众号、知乎、CSDN等）即可！"
                )
            elif user_text in ("/weekly", "周报"):
                try:
                    articles = await article_store.get_all(limit=50)
                    report = await weekly_review.generate_report(articles)
                    card = await weekly_review.format_weekly_card(report)
                    await feishu_client.send_card_message(
                        chat_id=chat_id,
                        card=card,
                    )
                except Exception as e:
                    logger.error(f"Weekly review failed: {e}")
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text=f"周报生成失败：{str(e)[:100]}",
                    )
            elif user_text == "/list":
                articles = await article_store.get_all()
                if not articles:
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text="📚 目前还没有处理过的文章。发一篇文章链接给我开始吧！"
                    )
                else:
                    lines = ["📚 **最近处理的文章：**"]
                    for a in articles[-5:]:
                        lines.append(f"  · {a.title[:30]}")
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text="\n".join(lines)
                    )
            else:
                # Try to extract URLs from the message
                urls = _extract_urls(user_text)
                if urls:
                    url = urls[0]
                    logger.info(f"Detected URL in message: {url}")
                    try:
                        article_id = await article_processor.process_fast(
                            url=url,
                            chat_id=chat_id,
                            source=ArticleSource.MANUAL,
                        )
                        await feishu_client.send_text_message(
                            chat_id=chat_id,
                            text=f"Processing article {article_id}... Please check summary card!",
                        )
                    except Exception as e:
                        logger.error(f"Failed to process URL: {e}")
                        await feishu_client.send_text_message(
                            chat_id=chat_id,
                            text=f"Error processing article: {str(e)[:100]}",
                        )
                else:
                    # No URL detected — general reply
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text=f"Received your message: {user_text[:50]}\nSend an article link to get a summary!",
                    )

        elif msg_type in ("share_chat", "share_user"):
            logger.info("Received share card - extracting link")
            shared_url = _extract_share_url(message.get("content", "{}"), msg_type)
            if shared_url:
                await feishu_client.send_text_message(
                    chat_id=chat_id,
                    text=f"收到分享！正在为你提取链接并生成知识卡片，请稍候...",
                )
                try:
                    article_id = await article_processor.process_fast(
                        url=shared_url,
                        chat_id=chat_id,
                        source=ArticleSource.ZHIHU if "zhihu" in shared_url
                        else ArticleSource.WEIXIN if "mp.weixin" in shared_url
                        else ArticleSource.MANUAL,
                    )
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text=f"已开始处理分享的文章：`{shared_url[:60]}`（ID: {article_id}）",
                    )
                except Exception as e:
                    logger.error(f"Failed to process share: {e}")
                    await feishu_client.send_text_message(
                        chat_id=chat_id,
                        text=f"分享处理失败：{str(e)[:100]}",
                    )
            else:
                await feishu_client.send_text_message(
                    chat_id=chat_id,
                    text="收到分享，但未提取到有效链接。请直接转发文章链接给我。",
                )

    return {"code": 0, "msg": "success"}


@router.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "grill-me"}


@router.post("/articles/process")
async def process_article_url(url: str, source: str = "manual") -> dict:
    """
    Manually trigger article processing by URL.
    """
    try:
        source_enum = ArticleSource(source) if source in [s.value for s in ArticleSource] else ArticleSource.MANUAL
        article_id = await article_processor.process_fast(
            url=url,
            chat_id="manual_trigger",
            source=source_enum,
        )
        return {"status": "queued", "article_id": article_id, "url": url, "source": source}
    except Exception as e:
        logger.error(f"Manual processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/articles")
async def list_articles(limit: int = 20, offset: int = 0) -> dict:
    """List processed articles."""
    articles = await article_store.get_all(limit=limit, offset=offset)
    return {
        "articles": [
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "source": a.source.value,
                "status": a.status.value,
                "word_count": a.word_count,
                "tags": a.tags,
                "created_at": a.created_at.isoformat(),
            }
            for a in articles
        ],
        "total": await article_store.count(),
        "limit": limit,
        "offset": offset,
    }


@router.get("/qa/ask")
async def ask_question(question: str) -> dict:
    """Ask a question about your knowledge base (RAG)."""
    # Placeholder — will use Qdrant + LLM for RAG later
    return {
        "question": question,
        "answer": "(RAG 问答功能开发中，敬请期待！)",
        "sources": [],
    }