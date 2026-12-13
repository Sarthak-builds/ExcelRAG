import asyncio
from collections.abc import Awaitable

from pydantic import BaseModel, Field

from excelrag.access.rule import SearchFilter
from excelrag.core.tracing import Tracing
from excelrag.embedding.embedder import Embedder
from excelrag.features.query.retrieval.fusion import fuse
from excelrag.features.query.retrieval.index import Hit, KeywordIndex, VectorIndex
from excelrag.features.query.retrieval.query import normalise_query
from excelrag.features.query.retrieval.rerank import Reranker, rerank

# The stage the model sees. The eval scores it; the services read it. One name, one place.
FINAL_STAGE = "final"


class RetrieverConfig(BaseModel):
    stage_size: int = Field(default=50, ge=1)  # candidates kept after each search and fusion
    final_k: int = Field(default=5, ge=1)  # what the model will see
    rrf_k: int = Field(default=60, ge=1)
    rerank_timeout_seconds: float = 5.0


class RetrievalResult(BaseModel):
    # Stage name -> hits, in order: vector, bm25, fused, reranked, final. Kept for the eval
    # (which stage lost the evidence?) and for the debug view later.
    stages: dict[str, list[Hit]]
    rerank_fallback: bool = False


class Retriever:
    """Question in, ranked row-groups out. Which stages run depends on what is given:
    vector only (A1), + keyword and RRF (A2), + reranker (A3)."""

    def __init__(
        self,
        embedder: Embedder,
        vector_index: VectorIndex,
        keyword_index: KeywordIndex | None = None,
        reranker: Reranker | None = None,
        config: RetrieverConfig | None = None,
        tracing: Tracing | None = None,
    ) -> None:
        self._embedder = embedder
        self._vector = vector_index
        self._keyword = keyword_index
        self._reranker = reranker
        self._config = config or RetrieverConfig()
        self._tracing = tracing or Tracing()

    async def _timed_search(self, name: str, search: Awaitable[list[Hit]]) -> list[Hit]:
        with self._tracing.span(f"retrieve.{name}") as span:
            hits = await search
            span.set_attribute("excelrag.candidates", len(hits))
            return hits

    async def search(self, question: str, user: SearchFilter) -> RetrievalResult:
        with self._tracing.span("retrieve") as span:
            result = await self._search(question, user)
            span.set_attribute("excelrag.rerank_fallback", result.rerank_fallback)
            return result

    async def _search(self, question: str, user: SearchFilter) -> RetrievalResult:
        query = normalise_query(question)
        size = self._config.stage_size
        (vector,) = await asyncio.to_thread(self._embedder.embed, [query.text])
        stages: dict[str, list[Hit]] = {}
        if self._keyword is None:
            stages["vector"] = await self._timed_search(
                "vector", self._vector.search(vector, user, size)
            )
            candidates = stages["vector"]
        else:
            # A failing stage raises: a silent half-result would hide the cause in the eval.
            stages["vector"], stages["bm25"] = await asyncio.gather(
                self._timed_search("vector", self._vector.search(vector, user, size)),
                self._timed_search(
                    "bm25", self._keyword.search(query.text, query.codes, user, size)
                ),
            )
            with self._tracing.span("retrieve.rrf") as rrf:
                stages["fused"] = fuse(
                    [stages["vector"], stages["bm25"]], self._config.rrf_k, top=size
                )
                rrf.set_attribute("excelrag.candidates", len(stages["fused"]))
            candidates = stages["fused"]
        fallback = False
        if self._reranker is not None:
            with self._tracing.span("rerank") as span:
                result = await rerank(
                    self._reranker,
                    query.text,
                    candidates,
                    top_k=size,
                    timeout_seconds=self._config.rerank_timeout_seconds,
                )
                span.set_attribute("excelrag.fallback", result.fallback)
            stages["reranked"], fallback = result.hits, result.fallback
            candidates = result.hits if not fallback else candidates
        stages[FINAL_STAGE] = candidates[: self._config.final_k]
        return RetrievalResult(stages=stages, rerank_fallback=fallback)
