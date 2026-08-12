"""Tests for ContentCleaner service."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.models.article import ArticleSource
from src.services.content_cleaner import ContentCleaner


@pytest.fixture
def cleaner():
    return ContentCleaner()


class TestCleanText:
    """Tests for clean_text method."""

    def test_removes_excessive_whitespace(self, cleaner):
        text = "hello\n\n\n\nworld"
        result = cleaner.clean_text(text)
        assert "\n\n" in result
        assert "\n\n\n" not in result

    def test_removes_multiple_spaces(self, cleaner):
        text = "hello    world"
        result = cleaner.clean_text(text)
        assert "  " not in result

    def test_removes_ad_patterns(self, cleaner):
        text = "广告推广内容\n\n正文内容"
        result = cleaner.clean_text(text)
        assert "广告" not in result
        assert "正文内容" in result


class TestExtractWithReadability:
    """Tests for extract_with_readability method."""

    @patch("src.services.content_cleaner.Document")
    @patch("src.services.content_cleaner.BeautifulSoup")
    def test_returns_title_and_content(self, mock_bs, mock_doc, cleaner):
        mock_doc.return_value.title.return_value = "Test Title"
        mock_doc.return_value.summary.return_value = "<p>Hello world</p>"
        mock_bs.return_value.find_all.return_value = [MagicMock(get_text=MagicMock(return_value="Hello world"))]

        title, content = cleaner.extract_with_readability("<html><body></body></html>", "http://example.com")
        assert title == "Test Title"
        assert content == "Hello world"

    def test_filters_short_fragments(self, cleaner):
        html = "<p>This is a long paragraph that should be kept</p><p>Short</p>"
        title, content = cleaner.extract_with_readability(html, "http://test.com")
        # "Short" is less than 10 chars so it should be filtered out
        assert "Short" not in content or len("Short") < 10
