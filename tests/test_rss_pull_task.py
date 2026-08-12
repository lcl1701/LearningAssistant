"""Tests for the RSS pull Celery task wiring (eager mode)."""

from unittest.mock import AsyncMock, patch

from src.pipeline import tasks


class TestPullRssFeeds:
    @patch.object(tasks.settings, "rss_feed_urls", "")
    def test_no_feeds_configured(self):
        result = tasks.pull_rss_feeds.apply().get()
        assert result["status"] == "ok"
        assert result["pulled"] == 0

    @patch.object(tasks.settings, "rss_feed_urls", "http://feed.example/feed.xml")
    @patch.object(tasks.settings, "rss_notify_chat_ids", "oc_test_chat")
    def test_pulls_and_uses_fetcher_and_processor(self):
        # Fetcher returns one new article
        from src.models.article import Article

        article = Article(
            title="RSS article",
            url="http://example.com/rss/1",
            source="rss",
            raw_content="some content",
        )

        with patch.object(tasks, "RssFetcher") as MockFetcher:
            fetcher = MockFetcher.return_value
            fetcher.create_articles_from_feed = AsyncMock(return_value=[article])
            fetcher.close = AsyncMock(return_value=None)

            with patch.object(tasks, "ArticleProcessor") as MockProc:
                proc = MockProc.return_value
                proc.process_fast = AsyncMock(return_value="art_000001")

                with patch.object(tasks, "ContentCleaner"):
                    with patch.object(tasks, "LLMService"):
                        with patch.object(tasks, "FeishuClient"):
                            with patch.object(tasks, "DedupEngine"):
                                with patch.object(tasks, "ArticleStore") as MockStore:
                                    store = MockStore.return_value
                                    store.get_links = AsyncMock(return_value=set())
                                    store.save = AsyncMock(return_value="art_000000")

                                    result = tasks.pull_rss_feeds.apply().get()

        assert result["pulled"] == 1
        proc.process_fast.assert_called_once()
        kwargs = proc.process_fast.call_args.kwargs
        assert kwargs["source"].value == "rss"
