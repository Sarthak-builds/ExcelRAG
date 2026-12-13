from collections.abc import Callable, Mapping
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import RerankFallbackError
from excelrag.embedding.embedder import Embedder
from excelrag.features.evaluate.eval.baseline_store import BaselineVectorIndex
from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.features.query.retrieval.index import Hit, KeywordIndex, VectorIndex
from excelrag.features.query.retrieval.keyword import PostgresKeywordIndex
from excelrag.features.query.retrieval.rerank import Reranker
from excelrag.features.query.retrieval.retriever import RetrievalResult, Retriever, RetrieverConfig
from excelrag.features.query.retrieval.vector import PostgresVectorIndex

Ablation = Literal["A0", "A1", "A2", "A3"]
ABLATIONS: tuple[Ablation, ...] = ("A0", "A1", "A2", "A3")
# Architecture §12.4. A0: fixed chunks, vector only, no filters. A1: row-groups (with the
# security filters, which are never optional in real search). A2: + BM25 and RRF. A3: + rerank.


def evidence_refs(hits: list[Hit], key_of: Callable[[str], str]) -> list[EvidenceRef]:
    return [
        EvidenceRef(
            workbook=key_of(h.workbook_id), sheet=h.sheet, row_start=h.row_start, row_end=h.row_end
        )
        for h in hits
    ]


def build_retriever(
    ablation: Ablation,
    *,
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    reranker: Reranker | None,
    config: RetrieverConfig,
    codes_boost: float,
) -> Retriever:
    vector: VectorIndex = (
        BaselineVectorIndex(sessions) if ablation == "A0" else PostgresVectorIndex(sessions)
    )
    keyword: KeywordIndex | None = (
        PostgresKeywordIndex(sessions, codes_boost) if ablation in ("A2", "A3") else None
    )
    return Retriever(embedder, vector, keyword, reranker if ablation == "A3" else None, config)


def key_function(ablation: Ablation, keys: Mapping[str, str]) -> Callable[[str], str]:
    """A0 stores the file path itself as the workbook id; the others store a workbook uuid."""
    return (lambda w: w) if ablation == "A0" else (lambda w: keys[w])


def ensure_reranked(ablation: Ablation, found: RetrievalResult) -> None:
    """A3 means "with the reranker". A search that fell back to the fused order is not A3, and a
    report that says it is would be wrong, so the run stops (raise RERANK_TIMEOUT_SECONDS)."""
    if ablation == "A3" and found.rerank_fallback:
        raise RerankFallbackError("the reranker timed out or failed; raise RERANK_TIMEOUT_SECONDS")


def build_pipeline(
    ablation: Ablation,
    *,
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    reranker: Reranker | None,
    keys: Mapping[str, str],
    tenant_id: str,
    config: RetrieverConfig,
    codes_boost: float,
) -> Pipeline:
    retriever = build_retriever(
        ablation,
        sessions=sessions,
        embedder=embedder,
        reranker=reranker,
        config=config,
        codes_boost=codes_boost,
    )
    key_of = key_function(ablation, keys)

    async def pipeline(question: str, user: User) -> PipelineResult:
        found = await retriever.search(
            question, SearchFilter(tenant_id=tenant_id, groups=user.groups)
        )
        ensure_reranked(ablation, found)
        return PipelineResult(stages={n: evidence_refs(h, key_of) for n, h in found.stages.items()})

    return pipeline
