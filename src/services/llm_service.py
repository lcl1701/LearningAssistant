"""LLM service — supports OpenAI & Anthropic protocols via aggregated API."""

import json
from typing import Optional

from anthropic import AsyncAnthropic
from loguru import logger
from openai import AsyncOpenAI

from src.config.settings import settings
from src.models.llm import SummaryOutput


SUMMARY_SYSTEM_PROMPT = """你是一个专业的学习助手，负责帮用户整理和总结文章。

请对以下文章进行深度处理，输出 JSON 格式（不要包含 markdown 代码块标记）：

{
  "summary": "核心摘要（300字以内，重新组织文章逻辑，不是简单摘抄）",
  "key_points": ["观点1（50字以内）", "观点2（50字以内）"],
  "action_items": ["可操作行动项1", "行动项2"],
  "tags": ["标签1", "标签2", "标签3"],
  "markmap_markdown": "用缩进格式表示文章层级结构，用于生成思维导图\n- 主题\n  - 子主题1\n  - 子主题2",
  "golden_quotes": ["金句1", "金句2"]
}

要求：
1. summary 不是原文缩写，而是重新组织逻辑后的结构化总结
2. key_points 提取 3-8 个核心观点
3. action_items 提取文章中提到的可实践建议
4. tags 自动生成 3-5 个中文标签
5. markmap_markdown 用 - 缩进表示层级结构
6. golden_quotes 提取 0-3 句原文金句
"""

MINDMAP_SYSTEM_PROMPT = """输出纯净的 markdown 列表结构，用于生成思维导图。不要额外说明文字。用 - 缩进表示层级关系。"""


class LLMService:
    """
    LLM service supporting both OpenAI and Anthropic protocols.
    Auto-detects protocol to use based on configured API keys:
    1. If ANTHROPIC_API_KEY is set -> use Anthropic client
    2. If OPENAI_API_KEY is set -> use OpenAI client
    """

    def __init__(self) -> None:
        self._openai_client: Optional[AsyncOpenAI] = None
        self._anthropic_client: Optional[AsyncAnthropic] = None

    def _get_openai_client(self) -> AsyncOpenAI:
        if self._openai_client is None:
            self._openai_client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
        return self._openai_client

    def _get_anthropic_client(self) -> AsyncAnthropic:
        if self._anthropic_client is None:
            kwargs: dict = {"api_key": settings.anthropic_api_key}
            if settings.anthropic_base_url:
                kwargs["base_url"] = settings.anthropic_base_url
            self._anthropic_client = AsyncAnthropic(**kwargs)
        return self._anthropic_client

    def _use_anthropic(self) -> bool:
        return bool(settings.anthropic_api_key)

    def _use_openai(self) -> bool:
        return bool(settings.openai_api_key)

    async def generate_summary(self, content: str, title: str = "") -> SummaryOutput:
        """Generate structured summary from cleaned article content."""
        truncated = content[:15000]
        prompt = f"文章标题：{title}\n\n文章正文：\n{truncated}"

        if self._use_anthropic():
            return await self._summary_anthropic(prompt)
        if self._use_openai():
            return await self._summary_openai(prompt)
        return SummaryOutput(
            summary="[错误：未配置 API Key，请在 .env 中设置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY]"
        )

    async def _summary_openai(self, prompt: str) -> SummaryOutput:
        client = self._get_openai_client()
        try:
            response = await client.chat.completions.create(
                model=settings.llm_summary_model,
                messages=[
                    {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=4096,
            )
            raw = response.choices[0].message.content or "{}"
            return self._parse_summary(raw)
        except Exception as e:
            logger.error(f"OpenAI summary error: {e}")
            return SummaryOutput(summary=f"[LLM 调用失败: {str(e)[:80]}]")

    async def _summary_anthropic(self, prompt: str) -> SummaryOutput:
        client = self._get_anthropic_client()
        try:
            response = await client.messages.create(
                model=settings.llm_summary_model,
                system=SUMMARY_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=4096,
            )
            raw = response.content[0].text if response.content else "{}"
            return self._parse_summary(raw)
        except Exception as e:
            logger.error(f"Anthropic summary error: {e}")
            return SummaryOutput(summary=f"[LLM 调用失败: {str(e)[:80]}]")

    async def generate_markmap(self, content: str, title: str = "") -> str:
        """Generate Markmap markdown structure from article content."""
        prompt = (
            f"请将以下文章内容提炼为思维导图结构，用 markdown 列表格式（- 缩进）表示：\n\n"
            f"标题：{title}\n\n内容：{content[:8000]}"
        )
        if self._use_anthropic():
            return await self._markmap_anthropic(prompt)
        if self._use_openai():
            return await self._markmap_openai(prompt)
        return ""

    async def _markmap_openai(self, prompt: str) -> str:
        client = self._get_openai_client()
        try:
            resp = await client.chat.completions.create(
                model=settings.llm_cheap_model,
                messages=[
                    {"role": "system", "content": MINDMAP_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=2048,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"OpenAI markmap error: {e}")
            return ""

    async def _markmap_anthropic(self, prompt: str) -> str:
        client = self._get_anthropic_client()
        try:
            resp = await client.messages.create(
                model=settings.llm_cheap_model,
                system=MINDMAP_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=2048,
            )
            return resp.content[0].text if resp.content else ""
        except Exception as e:
            logger.error(f"Anthropic markmap error: {e}")
            return ""

    @staticmethod
    def _parse_summary(raw: str) -> SummaryOutput:
        """Parse LLM JSON response, with safety cleanup."""
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.removeprefix("```json").removeprefix("```").strip()
        if raw.endswith("```"):
            raw = raw.removesuffix("```").strip()
        try:
            data = json.loads(raw)
            return SummaryOutput(**data)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return SummaryOutput(summary="[LLM 返回格式解析失败]")

    async def generate_embedding(self, text: str) -> Optional[list[float]]:
        """Generate an embedding vector for the given text.

        Uses the OpenAI-compatible embeddings endpoint:
        POST {base_url}/embeddings {model, input[text]}
        Falls back gracefully (returns None) if no OpenAI key or on error.
        """
        text = text.strip()
        if not text:
            return None
        # Embedding requires the OpenAI protocol endpoint; Anthropic has no
        # embeddings API, so require an OpenAI-compatible key/base_url.
        if not settings.openai_api_key:
            logger.warning("No OPENAI_API_KEY configured; cannot generate embedding")
            return None
        client = self._get_openai_client()
        try:
            resp = await client.embeddings.create(
                model=settings.llm_embedding_model,
                input=text[:8000],
            )
            return resp.data[0].embedding
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return None

    async def close(self) -> None:
        self._openai_client = None
        self._anthropic_client = None
