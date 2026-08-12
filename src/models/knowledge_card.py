"""Knowledge card model - the final output stored in Feishu Docs."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class KnowledgeCardCreate(BaseModel):
    """Input to create a knowledge card in Feishu."""

    article_id: str
    title: str
    author: str = ""
    url: str = ""
    source: str = ""
    
    # LLM-generated content
    summary: str = ""
    key_points: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    markmap_markdown: str = ""  # Markdown for Markmap rendering
    related_articles: list[dict] = Field(default_factory=list)
    
    read_at: datetime = Field(default_factory=datetime.now)


class KnowledgeCard(BaseModel):
    """Stored knowledge card metadata."""

    id: str
    feishu_doc_token: str = ""  # Feishu document token
    article_id: str
    title: str
    summary: str = ""
    tags: list[str] = Field(default_factory=list)
    feishu_url: str = ""
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
