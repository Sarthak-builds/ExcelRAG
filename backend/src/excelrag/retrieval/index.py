import math
from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel

from excelrag.indexing.embedder import Vector
from excelrag.retrieval.filters import SearchFilter


class Hit(BaseModel):
    """One row-group found by a search. Eval labels use sheet and rows, never `chunk_id`."""

    chunk_id: str
    workbook_id: str
    workbook_name: str
    sheet: str
    row_start: int
    row_end: int
    text: str
    score: float  # higher is better, only comparable inside one search


class VectorIndex(Protocol):
    async def search(self, vector: Vector, search_filter: SearchFilter, k: int) -> list[Hit]:
        """The k nearest row-groups that the filter allows."""
        ...


class FakeEntry(BaseModel):
    hit: Hit
    vector: Vector
    tenant_id: str
    access_groups: list[str]
    is_current: bool


class FakeVectorIndex:
    """In-memory index for unit tests. It applies the filter, like the real one."""

    def __init__(self, entries: Sequence[FakeEntry]) -> None:
        self._entries = list(entries)

    async def search(self, vector: Vector, search_filter: SearchFilter, k: int) -> list[Hit]:
        allowed = [e for e in self._entries if _allowed(e, search_filter)]
        scored = [e.hit.model_copy(update={"score": _cosine(vector, e.vector)}) for e in allowed]
        return sorted(scored, key=lambda h: h.score, reverse=True)[:k]


def _allowed(entry: FakeEntry, search_filter: SearchFilter) -> bool:
    return (
        entry.tenant_id == search_filter.tenant_id
        and entry.is_current
        and bool(set(entry.access_groups) & set(search_filter.groups))
        and (
            search_filter.workbook_ids is None
            or entry.hit.workbook_id in {str(i) for i in search_filter.workbook_ids}
        )
    )


def _cosine(a: Vector, b: Vector) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0
