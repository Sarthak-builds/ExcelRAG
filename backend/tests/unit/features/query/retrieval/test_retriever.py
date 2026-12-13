import asyncio
from collections.abc import Sequence

import pytest

from excelrag.access.rule import SearchFilter
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.rerank import FakeReranker
from excelrag.features.query.retrieval.retriever import Retriever, RetrieverConfig

EMBEDDER = FakeEmbedder(16)
USER = SearchFilter(tenant_id="acme", groups=["finance"])
TEXTS = ["invoice sharma traders", "stock cement indore", "salary asha", "ledger voucher"]


def _entry(n: int, text: str, **changes: object) -> FakeEntry:
    hit = Hit(chunk_id=f"c{n}", workbook_id="w", workbook_name="a.xlsx", sheet="S",
              row_start=n + 2, row_end=n + 2, text=text, score=0.0)  # fmt: skip
    fields: dict[str, object] = {
        "tenant_id": "acme",
        "access_groups": ["finance"],
        "is_current": True,
    }
    return FakeEntry(hit=hit, vector=EMBEDDER.embed([text])[0], **{**fields, **changes})


def _entries(**changes: object) -> list[FakeEntry]:
    return [_entry(n, t, **changes) for n, t in enumerate(TEXTS)]


def _retriever(keyword: bool = True, reranker: bool = True, **config: int) -> Retriever:
    entries = _entries()
    return Retriever(
        EMBEDDER,
        FakeVectorIndex(entries),
        FakeKeywordIndex(entries) if keyword else None,
        FakeReranker() if reranker else None,
        RetrieverConfig(**config),
    )


async def test_search_records_every_stage_when_hybrid_and_rerank_are_on() -> None:
    result = await _retriever().search("stock cement indore", USER)
    assert list(result.stages) == ["vector", "bm25", "fused", "reranked", "final"]
    assert result.stages["final"][0].chunk_id == "c1"


async def test_search_is_vector_only_when_no_keyword_index_is_given() -> None:
    result = await _retriever(keyword=False, reranker=False).search("stock cement indore", USER)
    assert list(result.stages) == ["vector", "final"]
    assert result.stages["final"][0].chunk_id == "c1"


async def test_search_cuts_final_to_final_k() -> None:
    result = await _retriever(final_k=2).search("stock cement", USER)
    assert len(result.stages["final"]) == 2


async def test_search_applies_the_user_filter_in_every_stage() -> None:
    result = await _retriever().search("stock", SearchFilter(tenant_id="other", groups=["finance"]))
    assert all(stage == [] for stage in result.stages.values())


async def test_search_reports_fallback_when_reranker_fails() -> None:
    class Broken:
        def score(self, query: str, texts: Sequence[str]) -> list[float]:
            raise RuntimeError("down")

    entries = _entries()
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries), Broken())
    result = await retriever.search("stock cement", USER)
    assert result.rerank_fallback is True
    assert result.stages["final"] == result.stages["fused"][:5]


async def test_search_raises_when_a_search_stage_fails() -> None:
    class Failing:
        async def search(self, *args: object) -> list[Hit]:
            raise ConnectionError("database is down")

    entries = _entries()
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), Failing(), None)
    with pytest.raises(ConnectionError):
        await retriever.search("stock", USER)


async def test_search_starts_both_searches_together() -> None:
    started: list[str] = []
    gate = asyncio.Event()

    class Waiting:
        def __init__(self, name: str) -> None:
            self.name = name

        async def search(self, *args: object) -> list[Hit]:
            started.append(self.name)
            if len(started) == 2:
                gate.set()
            await asyncio.wait_for(gate.wait(), timeout=1)  # only ends if the other one started
            return []

    retriever = Retriever(EMBEDDER, Waiting("vector"), Waiting("bm25"), None)
    await retriever.search("stock", USER)
    assert sorted(started) == ["bm25", "vector"]
