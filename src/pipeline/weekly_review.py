"""Weekly review generator — creates action item reviews."""

from datetime import datetime, timedelta
from typing import Optional

from loguru import logger


class WeeklyReviewGenerator:
    """Generates weekly action item review reports."""

    def __init__(self) -> None:
        pass

    async def generate_report(self, articles: list) -> dict:
        """
        Generate a weekly review report with action items.
        Returns structured report data.
        """
        today = datetime.now()
        week_ago = today - timedelta(days=7)

        new_items = []
        pending_items = []
        completed_items = []
        overdue_items = []

        for article in articles:
            if hasattr(article, "action_items") and article.action_items:
                for item in article.action_items:
                    pending_items.append({
                        "action": item,
                        "article_title": article.title,
                        "article_id": article.id,
                        "days_ago": (today - article.created_at).days,
                    })

        report = {
            "week_number": today.isocalendar()[1],
            "generated_at": today.isoformat(),
            "stats": {
                "total_pending": len(pending_items),
                "new_this_week": len(new_items),
                "completed_this_week": len(completed_items),
                "overdue": len(overdue_items),
            },
            "pending_items": pending_items[:10],
            "overdue_items": overdue_items,
        }

        return report

    async def format_weekly_card(self, report: dict) -> dict:
        """Format the report as a Feishu interactive card."""
        stats = report["stats"]

        card = {
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"每周行动项回顾 · 第{report['week_number']}周",
                },
                "template": "purple",
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": (
                        f"**统计：** 本周有 {stats['total_pending']} 个待完成行动项 "
                        f"（新增{stats['new_this_week']}个，已完成{stats['completed_this_week']}个）"
                    ),
                },
                {"tag": "hr"},
                {
                    "tag": "markdown",
                    "content": "**待完成：**" + self._format_items(report["pending_items"]),
                },
            ],
        }

        if report["overdue_items"]:
            card["elements"].append({
                "tag": "markdown",
                "content": "**已超期：**" + self._format_items(report["overdue_items"]),
            })

        return card

    def _format_items(self, items: list) -> str:
        """Format action items as markdown list."""
        if not items:
            return "\n暂无\n"
        lines = []
        for i, item in enumerate(items[:5], 1):
            lines.append(f"\n{i}. [ ] {item['action'][:60]} ← 《{item['article_title'][:20]}」({item['days_ago']}天前)")
        return "".join(lines)