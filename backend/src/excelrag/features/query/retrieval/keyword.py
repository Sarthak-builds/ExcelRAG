from collections.abc import Sequence

from sqlalchemy import Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import FILTER_CLAUSE, SearchFilter, filter_params
from excelrag.features.query.retrieval.index import Hit

_COLUMNS = """
    SELECT id, workbook_id::text AS workbook_id, workbook_name, version, sheet,
           row_start, row_end, text,
           pdb.score(id) AS score
    FROM chunks
"""
_TAIL = " ORDER BY score DESC LIMIT :k"
_BINDS = (
    bindparam("groups", type_=ARRAY(Text())),
    bindparam("workbook_ids", type_=ARRAY(UUID(as_uuid=True))),
)


def _statement(codes_boost: float | None) -> str:
    """`|||` matches any word of the question (BM25). Codes are matched in the `codes` column,
    which uses the whitespace tokenizer, so `INV/24-25/0412` stays one word (ADR-0004)."""
    match = "text ||| :query"
    if codes_boost is not None:
        match = f"({match} OR codes ||| CAST(:codes AS text)::pdb.boost({float(codes_boost)}))"
    return f"{_COLUMNS} WHERE {match} AND {FILTER_CLAUSE}{_TAIL}"


class PostgresKeywordIndex:
    def __init__(
        self, sessions: async_sessionmaker[AsyncSession], codes_boost: float = 3.0
    ) -> None:
        self._sessions = sessions
        self._codes_boost = codes_boost

    async def search(
        self, query: str, codes: Sequence[str], search_filter: SearchFilter, k: int
    ) -> list[Hit]:
        params: dict[str, object] = {**filter_params(search_filter), "query": query, "k": k}
        if codes:
            params["codes"] = " ".join(codes)
        statement = text(_statement(self._codes_boost if codes else None)).bindparams(*_BINDS)
        async with self._sessions() as session:
            rows = (await session.execute(statement, params)).mappings().all()
        return [Hit.from_row(row) for row in rows]
