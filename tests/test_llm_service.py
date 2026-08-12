"""Tests for LLMService parsing logic."""

import pytest

from src.models.llm import SummaryOutput
from src.services.llm_service import LLMService


class TestParseSummary:
    """Tests for _parse_summary static method."""

    def test_parse_valid_json(self):
        raw = '{"summary": "Test summary", "key_points": ["P1", "P2"], "tags": ["tag1"]}'
        result = LLMService._parse_summary(raw)
        assert isinstance(result, SummaryOutput)
        assert result.summary == "Test summary"
        assert len(result.key_points) == 2
        assert "tag1" in result.tags

    def test_parse_json_with_markdown_backticks(self):
        raw = '```json\n{"summary": "Test", "key_points": []}\n```'
        result = LLMService._parse_summary(raw)
        assert result.summary == "Test"

    def test_parse_json_with_only_closing_backticks(self):
        raw = '{"summary": "Test"}\n```'
        result = LLMService._parse_summary(raw)
        assert result.summary == "Test"

    def test_parse_invalid_json_returns_error(self):
        raw = '{invalid json}'
        result = LLMService._parse_summary(raw)
        assert "[LLM 返回格式解析失败]" in result.summary

    def test_parse_empty_object(self):
        raw = "{}"
        result = LLMService._parse_summary(raw)
        assert result.summary == ""
        assert result.key_points == []

    def test_parse_with_chinese_content(self):
        raw = '{"summary": "这是一篇关于AI的文章", "key_points": ["观点一"], "tags": ["AI", "科技"]}'
        result = LLMService._parse_summary(raw)
        assert result.summary == "这是一篇关于AI的文章"
        assert "AI" in result.tags
