from __future__ import annotations

import asyncio
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

import structlog
from pydantic import BaseModel

from excelrag.features.query.retrieval.index import Hit

if TYPE_CHECKING:
    from sentence_transformers import CrossEncoder

log = structlog.get_logger()


class Reranker(Protocol):
    """Scores each text against the query; higher means more relevant. Sync, like `Embedder`."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]: ...


class FakeReranker:
    """Score = share of query words found in the text, so tests can predict the order."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        query_words = set(query.lower().split())
        return [len(query_words & set(text.lower().split())) / len(query_words) for text in texts]


class RerankResult(BaseModel):
    hits: list[Hit]
    fallback: bool  # True: the reranker was too slow or failed, so the input order was kept


async def rerank(
    reranker: Reranker,
    question: str,
    candidates: Sequence[Hit],
    top_k: int,
    timeout_seconds: float = 5.0,
) -> RerankResult:
    """Order candidates by the cross-encoder (Slide 11) and keep the best `top_k`.

    A slow or failing model must not break search: we return the fused order and say so.
    (A timed-out thread cannot be stopped; it finishes in the background.)
    """
    if not candidates:
        return RerankResult(hits=[], fallback=False)
    texts = [c.text for c in candidates]
    try:
        scores = await asyncio.wait_for(
            asyncio.to_thread(reranker.score, question, texts), timeout=timeout_seconds
        )
    except Exception as error:  # noqa: BLE001 - any model failure falls back to the fused order
        log.warning("rerank_fallback", error=repr(error))
        return RerankResult(hits=list(candidates)[:top_k], fallback=True)
    ranked = sorted(zip(scores, candidates, strict=True), key=lambda pair: -pair[0])
    return RerankResult(
        hits=[hit.model_copy(update={"score": score}) for score, hit in ranked[:top_k]],
        fallback=False,
    )


class CrossEncoderReranker:
    """bge-reranker-v2-m3 through sentence-transformers. Loads on first use (2+ GB)."""

    def __init__(
        self, model_name: str, cache_dir: Path | None = None, batch_size: int = 16
    ) -> None:
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._batch_size = batch_size
        self._model: CrossEncoder | None = None

    def _load(self) -> CrossEncoder:
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(
                self._model_name,
                cache_folder=str(self._cache_dir) if self._cache_dir else None,
                max_length=512,
            )
        return self._model

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        pairs = [(query, text) for text in texts]
        scores = self._load().predict(pairs, batch_size=self._batch_size)
        return [float(s) for s in scores]
