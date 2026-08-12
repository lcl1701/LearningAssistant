"""Tests for Celery task registration and eager execution."""

from src.celery_app import celery_app
from src.pipeline import tasks

# Force tasks to run inline (no real Redis broker needed for unit tests).
celery_app.conf.task_always_eager = True
celery_app.conf.task_eager_propagates = True


class TestTaskRegistration:
    """Verify all three tasks are registered on the Celery app."""

    def test_process_article_registered(self):
        assert tasks.process_article.name in celery_app.tasks

    def test_generate_weekly_review_registered(self):
        assert tasks.generate_weekly_review.name in celery_app.tasks

    def test_pull_rss_feeds_registered(self):
        assert tasks.pull_rss_feeds.name in celery_app.tasks

    def test_lazy_push_rss(self):
        res = tasks.pull_rss_feeds.delay()
        # runs inline in eager mode -> no broker needed
        assert res.get()["status"] == "ok"


class TestBeatSchedule:
    """Verify beat schedule wires to real registered tasks."""

    def test_beat_targets_registered_tasks(self):
        for name, conf in celery_app.conf.beat_schedule.items():
            assert conf["task"] in celery_app.tasks, f"{name} -> {conf['task']}"

    def test_weekly_review_schedule(self):
        conf = celery_app.conf.beat_schedule["weekly-review"]
        assert conf["task"] == "src.pipeline.tasks.generate_weekly_review"
        assert conf["schedule"] == 604800

    def test_rss_pull_schedule(self):
        conf = celery_app.conf.beat_schedule["rss-pull"]
        assert conf["task"] == "src.pipeline.tasks.pull_rss_feeds"
        assert conf["schedule"] == 3600
