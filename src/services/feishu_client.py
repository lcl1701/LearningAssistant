"""Feishu API client - handles bot messaging and document creation."""

import json
from typing import Optional

from loguru import logger
from lark_oapi import Client
from lark_oapi.api.im.v1 import CreateMessageRequest, CreateMessageRequestBody
from lark_oapi.api.docx.v1 import (
    Block,
    CreateDocumentBlockChildrenRequest,
    CreateDocumentBlockChildrenRequestBody,
    CreateDocumentRequest,
    CreateDocumentRequestBody,
    Divider,
    Text,
    TextElement,
    TextRun,
)

from src.config.settings import settings


class FeishuClient:
    """Client for interacting with Feishu Open APIs."""

    def __init__(self) -> None:
        self._client: Optional[Client] = None

    @property
    def is_configured(self) -> bool:
        """Check if Feishu credentials are configured."""
        return bool(settings.feishu_app_id and settings.feishu_app_secret)

    def _get_client(self) -> Client:
        if self._client is None:
            if not self.is_configured:
                raise RuntimeError(
                    "Feishu is not configured. "
                    "Please set FEISHU_APP_ID and FEISHU_APP_SECRET in .env"
                )
            logger.info(f"Initializing Feishu client (App ID: {settings.feishu_app_id[:10]}...)")
            self._client = (
                Client.builder()
                .app_id(settings.feishu_app_id)
                .app_secret(settings.feishu_app_secret)
                .build()
            )
        return self._client

    async def send_text_message(self, chat_id: str, text: str) -> bool:
        """Send a plain text message to a Feishu chat."""
        client = self._get_client()
        content = json.dumps({"text": text})

        request = (
            CreateMessageRequest.builder()
            .receive_id_type("chat_id")
            .request_body(
                CreateMessageRequestBody.builder()
                .receive_id(chat_id)
                .msg_type("text")
                .content(content)
                .build()
            )
            .build()
        )

        try:
            response = await client.request(request)
            if not response.success():
                logger.error(f"Failed to send message: {response.code} {response.msg}")
                return False
            return True
        except Exception as e:
            logger.error(f"Feishu send message error: {e}")
            return False

    async def send_card_message(self, chat_id: str, card: dict) -> bool:
        """Send an interactive card message."""
        client = self._get_client()
        content = json.dumps(card)

        request = (
            CreateMessageRequest.builder()
            .receive_id_type("chat_id")
            .request_body(
                CreateMessageRequestBody.builder()
                .receive_id(chat_id)
                .msg_type("interactive")
                .content(content)
                .build()
            )
            .build()
        )

        try:
            response = await client.request(request)
            if not response.success():
                logger.error(f"Failed to send card: {response.code} {response.msg}")
                return False
            return True
        except Exception as e:
            logger.error(f"Feishu send card error: {e}")
            return False

    async def create_document(self, title: str, content_block: Optional[dict] = None) -> Optional[str]:
        """Create a new document in Feishu Docs and return its doc_token."""
        client = self._get_client()

        request = (
            CreateDocumentRequest.builder()
            .request_body(
                CreateDocumentRequestBody.builder().title(title).build()
            )
            .build()
        )

        try:
            response = await client.request(request)
            if not response.success():
                logger.error(f"Failed to create doc: {response.code} {response.msg}")
                return None

            doc_token = response.data.document.document_id
            if content_block:
                await self._add_blocks_to_doc(doc_token, content_block)
            return doc_token
        except Exception as e:
            logger.error(f"Feishu create document error: {e}")
            return None

    @staticmethod
    def _text_block(content: str, heading_level: Optional[int] = None) -> Block:
        """Build a single text block (plain paragraph by default, or a heading)."""
        text = Text.builder().elements(
            [TextElement.builder().text_run(TextRun.builder().content(content).build()).build()]
        ).build()
        builder = Block.builder()
        # Feishu docx BlockType: TEXT=1, HEADING1=3, HEADING2=4, HEADING3=5
        if heading_level == 1:
            builder.block_type(3).heading1(text)
        elif heading_level == 2:
            builder.block_type(4).heading2(text)
        elif heading_level == 3:
            builder.block_type(5).heading3(text)
        else:
            builder.block_type(1).text(text)
        return builder.build()

    @staticmethod
    def _bullet_block(content: str) -> Block:
        """Build a bullet item (BlockType BULLET=12)."""
        text = Text.builder().elements(
            [TextElement.builder().text_run(TextRun.builder().content(content).build()).build()]
        ).build()
        return Block.builder().block_type(12).bullet(text).build()

    @staticmethod
    def _ordered_block(content: str) -> Block:
        """Build an ordered item (BlockType ORDERED=13)."""
        text = Text.builder().elements(
            [TextElement.builder().text_run(TextRun.builder().content(content).build()).build()]
        ).build()
        return Block.builder().block_type(13).ordered(text).build()

    def _build_doc_blocks(self, card: dict) -> list[Block]:
        """Convert a knowledge-card dict into a list of Feishu document blocks."""
        blocks: list[Block] = []

        # Title heading
        blocks.append(self._text_block(card.get("title", "知识卡片"), heading_level=1))

        # Metadata line
        meta = card.get("url") or ""
        if card.get("article_id"):
            meta = f"{card.get('source', '')} | 文章ID: {card.get('article_id')}" + (f"\n原文链接: {meta}" if meta else "")
        if meta:
            blocks.append(self._text_block(meta))

        blocks.append(self._divider())

        # Summary
        blocks.append(self._text_block("📌 摘要", heading_level=3))
        blocks.append(self._text_block(card.get("summary") or "(无摘要)"))

        # Key points
        key_points = card.get("key_points") or []
        if key_points:
            blocks.append(self._text_block("💡 核心要点", heading_level=3))
            for point in key_points:
                blocks.append(self._bullet_block(point))

        # Action items
        action_items = card.get("action_items") or []
        if action_items:
            blocks.append(self._text_block("✅ 行动项", heading_level=3))
            for item in action_items:
                blocks.append(self._ordered_block(item))

        # Tags
        tags = card.get("tags") or []
        if tags:
            blocks.append(self._text_block("🏷️ 标签", heading_level=3))
            blocks.append(self._text_block("、".join(tags)))

        return blocks

    @staticmethod
    def _divider() -> Block:
        return Block.builder().block_type(22).divider(Divider.builder().build()).build()

    async def _add_blocks_to_doc(self, doc_token: str, content: dict) -> bool:
        """Add content blocks to an existing document (real write to Feishu Doc)."""
        if not content:
            logger.info(f"No content for doc {doc_token} — skipping block write")
            return True

        blocks = self._build_doc_blocks(content)
        if not blocks:
            return True

        client = self._get_client()
        request = (
            CreateDocumentBlockChildrenRequest.builder()
            .document_id(doc_token)
            .block_id("root")
            .request_body(
                CreateDocumentBlockChildrenRequestBody.builder()
                .children(blocks)
                .index(0)
                .build()
            )
            .build()
        )

        try:
            response = await client.request(request)
            if not response.success():
                logger.error(f"Failed to write doc blocks: {response.code} {response.msg}")
                return False
            logger.info(f"Wrote {len(blocks)} blocks to doc {doc_token}")
            return True
        except Exception as e:
            logger.error(f"Feishu write doc blocks error: {e}")
            return False

    async def upload_image(self, image_path: str) -> Optional[str]:
        """Upload an image and return image_key."""
        logger.info(f"Upload image placeholder: {image_path}")
        return None

    async def close(self) -> None:
        """Close the client."""
        self._client = None
