"""Tests for FeishuClient service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.feishu_client import FeishuClient


class TestBuildDocBlocks:
    """Tests for knowledge-card -> Feishu doc blocks building."""

    def test_text_block_plain(self):
        block = FeishuClient._text_block("hello")
        assert block is not None
        # Feishu docx BlockType TEXT=1
        assert block.block_type == 1
        assert block.text is not None

    def test_text_block_heading(self):
        block = FeishuClient._text_block("Title", heading_level=1)
        assert block is not None
        assert block.block_type == 3  # heading1
        assert block.heading1 is not None

    def test_build_doc_blocks_from_card(self):
        card = {
            "title": "Test",
            "article_id": "art_1",
            "url": "https://example.com/a",
            "source": "weixin",
            "summary": "Sum",
            "key_points": ["p1"],
            "action_items": ["a1"],
            "tags": ["Python"],
        }
        blocks = FeishuClient()._build_doc_blocks(card)
        assert len(blocks) >= 8
        assert any(b.block_type == 3 for b in blocks)  # a heading1 present
        assert any(b.block_type == 12 for b in blocks)  # a bullet present
        assert any(b.block_type == 13 for b in blocks)  # an ordered item present

    def test_build_doc_blocks_empty_sections(self):
        blocks = FeishuClient()._build_doc_blocks(
            {"title": "OnlyTitle", "summary": "S"}
        )
        assert len(blocks) >= 3
        assert all(b.block_type is not None for b in blocks)


class TestIsConfigured:
    """Tests for is_configured property."""

    @patch("src.services.feishu_client.settings")
    def test_configured_when_both_keys_set(self, mock_settings):
        mock_settings.feishu_app_id = "cli_test"
        mock_settings.feishu_app_secret = "secret123"
        client = FeishuClient()
        assert client.is_configured is True

    @patch("src.services.feishu_client.settings")
    def test_not_configured_without_app_id(self, mock_settings):
        mock_settings.feishu_app_id = ""
        mock_settings.feishu_app_secret = "secret123"
        client = FeishuClient()
        assert client.is_configured is False

    @patch("src.services.feishu_client.settings")
    def test_not_configured_without_app_secret(self, mock_settings):
        mock_settings.feishu_app_id = "cli_test"
        mock_settings.feishu_app_secret = ""
        client = FeishuClient()
        assert client.is_configured is False


class TestCreateDocument:
    """Tests for create_document method."""

    @patch("src.services.feishu_client.settings")
    def test_returns_none_when_not_configured(self, mock_settings):
        mock_settings.feishu_app_id = ""
        mock_settings.feishu_app_secret = ""
        client = FeishuClient()
        # Should raise RuntimeError when trying to get unconfigured client
        with pytest.raises(RuntimeError, match="Feishu is not configured"):
            import asyncio
            asyncio.run(client.create_document("Test Title"))
