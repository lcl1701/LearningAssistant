"""Tests for the embedding-based DedupEngine."""

from unittest.mock import AsyncMock

import pytest

from src.models.article import Article
from src.pipeline.dedup_engine import DedupEngine


class TestHashDedup:
    """Exact-hash dedup works without any LLM."""

    @pytest.mark.asyncio
    async def test_exact_hash_duplicate_detected(self):
        # generate_embedding returns None -> degrades to exact-hash path
        llm = AsyncMock()
        llm.generate_embedding = AsyncMock(return_value=None)
        engine = DedupEngine(llm=llm)

        art1 = Article(id="art_1", raw_content="identical content body here")
        await engine.update_index(art1)

        # exact same content -> duplicate
        assert await engine.is_duplicate("identical content body here") is True
        # different content -> not duplicate
        assert await engine.is_duplicate("a completely different text") is False

    @pytest.mark.asyncio
    async def test_empty_index_not_duplicate(self):
        engine = DedupEngine(llm=AsyncMock())
        assert await engine.is_duplicate("anything") is False


class TestCosine:
    def test_cosine_similar_vectors(self):
        rank_1 = DedupEngine._cosine([1, 0, 0], [1, 0, 0])
        assert rank_1 == pytest.approx(1.0)

        rank_05 = DedupEngine._cosine([1, 0, 0], [1, 1, 0])
        assert rank_05 == pytest.approx(0.7071, abs=1e-3)

        orth = DedupEngine._cosine([1, 0, 0], [0, 1, 0])
        assert orth == pytest.approx(0.0, abs=1e-6)

    def test_zero_vector_safe(self):
        assert DedupEngine._cosine([0, 0], [1, 0]) == 0.0
        assert DedupEngine._cosine([], [1, 0]) == 0.0


class TestEmbeddingSimilarity:
    @pytest.mark.asyncio
    async def test_embedding_duplicate_detected(self):
        # Fake embeddings where two docs are nearly identical
        llm = AsyncMock()
        # Return different fixed vectors; one "near" each other
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.999, 0.02, 0.0]  # ~ duplicate by threshold
        llm.generate_embedding = AsyncMock(side_effect=lambda text: (
            vec_a if "first" in text else vec_b
        ))
        engine = DedupEngine(llm=llm, similarity_threshold=0.8)

        await engine.update_index(Article(id="1", raw_content="first document body"))

        similar = await engine.find_similar("second document body", exclude_id="")
        assert len(similar) == 1
        assert similar[0][1] > 0.99  # very high cosine

    @pytest.mark.asyncio
    async def test_dissimilar_not_returned(self):
        llm = AsyncMock()
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 0.0, 1.0]  # orthogonal -> no match
        llm.generate_embedding = AsyncMock(side_effect=lambda q: (
            vec_a if "first" in str(q) else vec_b
        ))
        engine = DedupEngine(llm=llm, similarity_threshold=0.8)

        await engine.update_index(Article(id="1", raw_content="first document body"))

        similar = await engine.find_similar("unrelated OTHER body", exclude_id="")
        assert similar == []
