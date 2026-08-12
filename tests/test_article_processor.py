"""Tests for ArticleProcessor service."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.models.article import ArticleSource, ArticleStatus
from src.models.llm import SummaryOutput
from src.pipeline.article_processor import ArticleProcessor
from src.services.article_store import ArticleStore
from src.services.content_cleaner import ContentCleaner
from src.services.feishu_client import FeishuClient
from src.services.llm_service import LLMService
from src.pipeline.dedup_engine import DedupEngine


@pytest.fixture
def mock_cleaner():
    cleaner = AsyncMock(spec=ContentCleaner)
    cleaned = MagicMock()
    cleaned.title = "Test Article"
    cleaned.cleaned_content = "This is test content for processing."
    cleaned.word_count = 30
    cleaned.article_id = "art_000001"
    cleaner.clean_from_url = AsyncMock(return_value=cleaned)
    return cleaner


@pytest.fixture
def mock_llm():
    llm = AsyncMock(spec=LLMService)
    summary = SummaryOutput(
        summary="Test summary",
        key_points=["Point 1", "Point 2"],
        action_items=["Action 1"],
        tags=["test", "article"],
        markmap_markdown="- Root\n  - Child",
        golden_quotes=["Golden quote"],
    )
    llm.generate_summary = AsyncMock(return_value=summary)
    return llm


@pytest.fixture
def mock_feishu():
    feishu = AsyncMock(spec=FeishuClient)
    feishu.send_text_message = AsyncMock(return_value=True)
    feishu.send_card_message = AsyncMock(return_value=True)
    feishu.create_document = AsyncMock(return_value="doc_token_123")
    return feishu


@pytest.fixture
def mock_store():
    store = ArticleStore()
    return store


@pytest.fixture
def mock_dedup():
    dedup = DedupEngine()
    return dedup


@pytest.fixture
def processor(mock_cleaner, mock_llm, mock_feishu, mock_store, mock_dedup):
    return ArticleProcessor(
        cleaner=mock_cleaner,
        llm=mock_llm,
        feishu=mock_feishu,
        store=mock_store,
        dedup=mock_dedup,
    )


class TestBuildInstantCard:
    """Tests for instant card building."""

    def test_card_has_header(self, processor):
        from src.models.article import CleanedArticle
        from datetime import datetime
        cleaned = CleanedArticle(
            article_id="art_000001",
            title="Test Title",
            cleaned_content="content",
            word_count=100,
            source=ArticleSource.MANUAL,
            original_url="http://example.com",
        )
        summary = SummaryOutput(summary="Test summary", key_points=["Point 1"], tags=["tag1"])
        card = processor._build_instant_card(cleaned, summary)
        assert "header" in card
        assert "Test Title" in card["header"]["title"]["content"]

    def test_card_has_rating(self, processor):
        from src.models.article import CleanedArticle
        cleaned = CleanedArticle(
            article_id="art_000001",
            title="Test",
            cleaned_content="content",
            word_count=100,
            source=ArticleSource.MANUAL,
            original_url="http://example.com",
        )
        summary = SummaryOutput(
            summary="Summary",
            key_points=["P1", "P2", "P3", "P4", "P5"],
            action_items=["A1"],
            tags=["tag"],
        )
        card = processor._build_instant_card(cleaned, summary)
        # With 5+ key points and action items, should be 5 stars
        assert "⭐" in card["elements"][1]["content"]

    def test_estimate_rating_low(self, processor):
        summary = SummaryOutput(summary="Short")
        rating = processor._estimate_rating(summary)
        assert rating == 3  # Default rating

    def test_estimate_rating_high(self, processor):
        summary = SummaryOutput(
            summary="Long",
            key_points=["P1", "P2", "P3", "P4", "P5", "P6"],
            action_items=["A1"],
        )
        rating = processor._estimate_rating(summary)
        assert rating == 5  # Capped at max


class TestProcessFast:
    """Tests for fast processing flow."""

    @pytest.mark.asyncio
    async def test_process_fast_calls_all_services(self, processor, mock_cleaner, mock_llm, mock_feishu, mock_store):
        article_id = await processor.process_fast(
            url="http://example.com/article",
            chat_id="oc_test_chat",
            source=ArticleSource.MANUAL,
        )
        # Verify all services were called
        mock_cleaner.clean_from_url.assert_called_once()
        mock_llm.generate_summary.assert_called_once()
        mock_feishu.send_card_message.assert_called_once()
        assert article_id is not None
        assert article_id.startswith("art_")
