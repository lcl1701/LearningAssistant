"""Deduplication engine — finds duplicate and similar articles via embeddings.

Uses cosine similarity over LLM embedding vectors. When embeddings are
unavailable (no API key / LLM error) it degrades to exact content-hash dedup
so the pipeline never crashes.
"""
import hashlib
from typing import Optional

import numpy as np
from loguru import logger

from src.models.article import Article
from src.services.llm_service import LLMService

DEFAULT_SIMILARITY_THRESHOLD = 0.85   # deemed a duplicate
RECOMMEND_TOP_N = 5                   # related articles to surface


class DedupEngine:
    """Finds duplicate and similar articles using embeddings + cosine similarity."""

    def __init__(
        self,
        llm: Optional[LLMService] = None,
        similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    ) -> None:
        self._llm = llm or LLMService()
        self._similarity_threshold = similarity_threshold
        # article_id -> (content, embedding)
        self._index: dict[str, tuple[str, Optional[list[float]]]] = {}

    # ------------------------------------------------------------- indexing
    async def update_index(self, article: Article) -> None:
        """Index an article so future queries can find it."""
        content = (article.raw_content or "").strip()
        if not content:
            logger.debug(f"Skip indexing article {article.id}: no content")
            return
        emb = await self._llm.generate_embedding(content)  # may be None
        self._index[article.id] = (content, emb)
        logger.debug(f"Indexed article {article.id} (embedding={emb is not None})")

    # ------------------------------------------------------------- queries
    @staticmethod
    def _stable_hash(content: str) -> str:
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    async def is_duplicate(self, content: str) -> bool:
        """True if content is a near-duplicate of an already-indexed article."""
        content = (content or "").strip()
        if not content or not self._index:
            return False

        # 1) Exact hash match (fast path)
        content_hash = self._stable_hash(content)
        for article_id, (stored, _emb) in self._index.items():
            if stored and self._stable_hash(stored) == content_hash:
                logger.info(f"Exact duplicate: content matches article {article_id}")
                return True

        # 2) Embedding similarity
        emb = await self._llm.generate_embedding(content)
        if emb:
            for article_id, (_stored, stored_emb) in self._index.items():
                if stored_emb and self._cosine(emb, stored_emb) >= self._similarity_threshold:
                    logger.info(f"Similar duplicate: content ~ article {article_id}")
                    return True

        return False

    async def find_similar(
        self, content: str, exclude_id: str
    ) -> list[tuple[Article, float]]:
        """Return [(article, similarity)] for index items similar to `content`.

        Excludes the article whose id == exclude_id. Uses embedding cosine
        similarity; degrades to exact hash match when embeddings unavailable.
        """
        content = (content or "").strip()
        if not content or not self._index:
            return []

        content_hash = self._stable_hash(content)
        candidates: list[tuple[Article, float]] = []

        emb = await self._llm.generate_embedding(content)

        for article_id, (stored, stored_emb) in self._index.items():
            if article_id == exclude_id or not stored:
                continue
            placeholder = Article(id=article_id)
            if emb and stored_emb:
                score = self._cosine(emb, stored_emb)
                if score >= self._similarity_threshold:
                    candidates.append((placeholder, float(score)))
            elif stored and self._stable_hash(stored) == content_hash:
                candidates.append((placeholder, 1.0))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:10]

    async def recommend_similar(
        self, content: str, exclude_id: str = "", top_n: int = RECOMMEND_TOP_N
    ) -> list[tuple[Article, float]]:
        """Return neighbors regardless of duplicate threshold (for 'related').

        Useful for surfacing thematically-similar articles, not just dupes.
        """
        content = (content or "").strip()
        if not content or not self._index:
            return []

        emb = await self._llm.generate_embedding(content)
        if not emb:
            return []

        scored: list[tuple[Article, float]] = []
        for article_id, (_stored, stored_emb) in self._index.items():
            if article_id == exclude_id or not stored_emb:
                continue
            scored.append((Article(id=article_id), float(self._cosine(emb, stored_emb))))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]

    # ---------------------------------------------------------------- math
    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        arr_a = np.asarray(a, dtype=float)
        arr_b = np.asarray(b, dtype=float)
        denom = float(np.linalg.norm(arr_a) * np.linalg.norm(arr_b))
        if denom == 0.0:
            return 0.0
        return float(np.dot(arr_a, arr_b) / denom)
