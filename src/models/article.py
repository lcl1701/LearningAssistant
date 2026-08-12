"""Article data models."""

from datetime import datetime
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class ArticleSource(StrEnum):
    """Where the article came from."""

    WEIXIN = "weixin"           # 微信公众号
    ZHIHU = "zhihu"             # 知乎
    CSDN = "csdn"               # CSDN
    PERSONAL_BLOG = "personal"  # 个人网站/博客
    RSS = "rss"                 # RSS 拉取
    MANUAL = "manual"           # 用户手动转发
    OTHER = "other"


class ArticleStatus(StrEnum):
    """Processing status of an article."""

    RAW = "raw"              # 刚收到，未处理
    CLEANING = "cleaning"    # 正在清洗
    CLEANED = "cleaned"      # 已清洗，待LLM处理
    PROCESSING = "processing"  # 正在LLM处理
    COMPLETED = "completed"  # 已完成全部处理
    FAILED = "failed"        # 处理失败
    DUPLICATE = "duplicate"  # 重复文章
    MERGED = "merged"        # 已合并到其他文章


class ArticleBase(BaseModel):
    """Base article fields."""

    title: str = ""
    url: str = ""
    source: ArticleSource = ArticleSource.MANUAL
    author: str = ""
    raw_content: str = ""
    created_at: datetime = Field(default_factory=datetime.now)


class Article(ArticleBase):
    """Full article model with status tracking."""

    id: str = Field(default="", alias="article_id")
    cleaned_content: str = ""
    status: ArticleStatus = ArticleStatus.RAW
    error_message: str = ""
    word_count: int = 0
    processed_at: Optional[datetime] = None
    tags: list[str] = Field(default_factory=list)
    related_article_ids: list[str] = Field(default_factory=list)
    content_hash: str = ""

    model_config = {"populate_by_name": True}


class CleanedArticle(BaseModel):
    """Result after content cleaning."""

    article_id: str
    title: str
    author: str = ""
    cleaned_content: str
    word_count: int
    source: ArticleSource
    original_url: str
