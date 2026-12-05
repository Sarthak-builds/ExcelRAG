import math
from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel
from sqlalchemy import RowMapping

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
    version: int = 1  # of the workbook; shown to the model so it can name the version
    score: float  # higher is better, only comparable inside one search

    @classmethod
    def from_row(cls, row: RowMapping) -> "Hit":
        """A search result row: both Postgres searches select the same columns."""
        return cls(
            chunk_id=row["id"],
            workbook_id=row["workbook_id"],
            workbook_name=row["workbook_name"],
            sheet=row["sheet"],
            row_start=row["row_start"],
            row_end=row["row_end"],
            text=row["text"],
            version=row.get("version", 1),
            score=float(row["score"]),
        )


class VectorIndex(Protocol):
    async def search(self, vector: Vector, search_filter: SearchFilter, k: int) -> list[Hit]:
        """The k nearest row-groups that the filter allows."""
        ...


class KeywordIndex(Protocol):
    async def search(
        self, query: str, codes: Sequence[str], search_filter: SearchFilter, k: int
    ) -> list[Hit]:
        """The k best BM25 matches of `query` in the text, with exact `codes` boosted."""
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


class FakeKeywordIndex:
    """In-memory word match for unit tests: score = shared words, a code match counts triple."""

    def __init__(self, entries: Sequence[FakeEntry], codes: dict[str, str] | None = None) -> None:
        self._entries = list(entries)
        self._codes = codes or {}  # chunk_id -> the chunk's `codes` text

    async def search(
        self, query: str, codes: Sequence[str], search_filter: SearchFilter, k: int
    ) -> list[Hit]:
        words = set(query.lower().split())
        scored: list[Hit] = []
        for entry in self._entries:
            if not _allowed(entry, search_filter):
                continue
            own = set(self._codes.get(entry.hit.chunk_id, "").lower().split())
            score = len(words & set(entry.hit.text.lower().split()))
            score += 3 * len(own & {c.lower() for c in codes})
            if score:
                scored.append(entry.hit.model_copy(update={"score": float(score)}))
        return sorted(scored, key=lambda h: h.score, reverse=True)[:k]
