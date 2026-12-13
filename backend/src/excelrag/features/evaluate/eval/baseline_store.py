from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.embedding.embedder import Vector
from excelrag.features.evaluate.eval.baseline_chunks import BaselineChunk
from excelrag.features.query.retrieval.index import Hit

# Table `chunks_baseline` (migration 0002) is for the A0 ablation only. It has no tenant, no
# groups and no version, so it must never be used by real search.


def _literal(vector: Vector) -> str:
    return "[" + ",".join(repr(x) for x in vector) + "]"


async def replace_baseline(
    sessions: async_sessionmaker[AsyncSession],
    chunks: Sequence[BaselineChunk],
    vectors: Sequence[Vector],
) -> None:
    async with sessions.begin() as session:
        await session.execute(text("TRUNCATE chunks_baseline"))
        for chunk, vector in zip(chunks, vectors, strict=True):
            await session.execute(
                text(
                    "INSERT INTO chunks_baseline"
                    " (source, sheet, row_start, row_end, text, embedding)"
                    " VALUES (:source, :sheet, :row_start, :row_end, :text,"
                    " CAST(:vector AS vector))"
                ),
                {**chunk.model_dump(), "vector": _literal(vector)},
            )


class BaselineVectorIndex:
    """`VectorIndex` for A0. The filter is ignored on purpose: A0 is "no filters"."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def search(self, vector: Vector, search_filter: SearchFilter, k: int) -> list[Hit]:
        del search_filter
        statement = text(
            "SELECT id::text AS id, source AS workbook_id, source AS workbook_name, sheet,"
            " row_start, row_end, text, 1 - (embedding <=> CAST(:vector AS vector)) AS score"
            " FROM chunks_baseline ORDER BY embedding <=> CAST(:vector AS vector) LIMIT :k"
        )
        async with self._sessions() as session:
            rows = (
                await session.execute(statement, {"vector": _literal(vector), "k": k})
            ).mappings()
            return [Hit.from_row(row) for row in rows]
