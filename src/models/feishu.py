"""Feishu interaction models."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class FeishuEvent(BaseModel):
    """Raw Feishu event from webhook."""

    schema_v: str = Field(default="", alias="schema")
    header: dict = Field(default_factory=dict)
    event: dict = Field(default_factory=dict)


class FeishuMessage(BaseModel):
    """A message received from a user in Feishu chat."""

    message_id: str = ""
    chat_id: str = ""
    sender_id: str = ""
    text: str = ""
    message_type: str = "text"
    mentions: list[str] = Field(default_factory=list)
    received_at: datetime = Field(default_factory=datetime.now)


class FeishuCardMessage(BaseModel):
    """Card message to send to Feishu user."""

    chat_id: str
    title: str
    content: str
    card_type: str = "default"  # default, summary, weekly_report
    actions: list[dict] = Field(default_factory=list)
