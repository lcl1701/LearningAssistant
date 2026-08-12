"""LLM interaction models."""

from typing import Optional
from pydantic import BaseModel, Field


class LLMResponse(BaseModel):
    """Generic structured response from LLM calls."""
    
    raw_text: str = ""
    success: bool = True
    error_message: str = ""
    usage: dict = Field(default_factory=dict)


class SummaryOutput(BaseModel):
    """Structured output from the summary LLM call."""
    
    summary: str = ""
    key_points: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    markmap_markdown: str = ""
    golden_quotes: list[str] = Field(default_factory=list)
    
    model_config = {"populate_by_name": True}


class TagOutput(BaseModel):
    """Auto-generated tags."""

    tags: list[str] = Field(default_factory=list)
    confidence: dict[str, float] = Field(default_factory=dict)
