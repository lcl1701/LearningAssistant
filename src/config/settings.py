"""Application configuration via pydantic-settings."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Application settings loaded from environment variables (.env)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- LLM ----
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""

    llm_summary_model: str = "claude-sonnet-4-20250514"
    llm_cheap_model: str = "gpt-4o-mini"
    llm_embedding_model: str = "text-embedding-3-small"

    # ---- Feishu ----
    feishu_app_id: str = ""
    feishu_app_secret: str = ""
    feishu_bot_name: str = "学习助手"
    feishu_knowledge_space_token: str = ""

    # ---- Redis ----
    redis_url: str = "redis://localhost:6379/0"

    # ---- PostgreSQL ----
    database_url: str = ""

    # ---- Qdrant ----
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "articles"

    # ---- App ----
    app_env: Literal["development", "production"] = "development"
    app_log_level: str = "DEBUG"
    app_max_retries: int = 3
    app_request_timeout: int = 30

    # ---- RSS ----
    # Comma-separated feed URLs used by the RSS pull task
    rss_feed_urls: str = ""
    # Comma-separated list of chats that receive RSS notifications
    rss_notify_chat_ids: str = ""


# Global singleton
settings = AppSettings()

# Convenience paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
