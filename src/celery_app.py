"""Celery configuration for async task processing."""

from celery import Celery

from src.config.settings import settings

celery_app = Celery(
    "grill_me",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "src.pipeline.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "weekly-review": {
            "task": "src.pipeline.tasks.generate_weekly_review",
            "schedule": 604800,  # Every 7 days
            "kwargs": {},
        },
        "rss-pull": {
            "task": "src.pipeline.tasks.pull_rss_feeds",
            "schedule": 3600,  # Every hour
            "kwargs": {},
        },
    },
)
