"""Tests for WeeklyReviewGenerator."""

import pytest
from datetime import datetime, timedelta

from src.pipeline.weekly_review import WeeklyReviewGenerator


class TestGenerateReport:
    """Tests for generate_report method."""

    @pytest.mark.asyncio
    async def test_empty_articles(self):
        gen = WeeklyReviewGenerator()
        report = await gen.generate_report([])
        assert report["stats"]["total_pending"] == 0
        assert report["week_number"] > 0

    @pytest.mark.asyncio
    async def test_articles_with_action_items(self):
        gen = WeeklyReviewGenerator()

        class MockArticle:
            def __init__(self, title, action_items):
                self.title = title
                self.action_items = action_items
                self.id = "art_001"
                self.created_at = datetime.now() - timedelta(days=2)

        articles = [
            MockArticle("Test Article", ["Action 1", "Action 2"]),
        ]
        report = await gen.generate_report(articles)
        assert report["stats"]["total_pending"] == 2


class TestFormatWeeklyCard:
    """Tests for format_weekly_card method."""

    @pytest.mark.asyncio
    async def test_card_has_header(self):
        gen = WeeklyReviewGenerator()
        report = {
            "week_number": 42,
            "generated_at": "2024-01-01T00:00:00",
            "stats": {"total_pending": 5, "new_this_week": 2, "completed_this_week": 1, "overdue": 0},
            "pending_items": [],
            "overdue_items": [],
        }
        card = await gen.format_weekly_card(report)
        assert "header" in card
        assert "第42周" in card["header"]["title"]["content"]

    @pytest.mark.asyncio
    async def test_card_has_pending_section(self):
        gen = WeeklyReviewGenerator()
        report = {
            "week_number": 42,
            "generated_at": "2024-01-01T00:00:00",
            "stats": {"total_pending": 3, "new_this_week": 3, "completed_this_week": 0, "overdue": 0},
            "pending_items": [{"action": "Do something", "article_title": "Test", "days_ago": 1}],
            "overdue_items": [],
        }
        card = await gen.format_weekly_card(report)
        elements_text = str(card["elements"])
        assert "待完成" in elements_text
