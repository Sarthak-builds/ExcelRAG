from sqlalchemy import RowMapping, Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.indexing.embedder import Vector
from excelrag.retrieval.filters import FILTER_CLAUSE, SearchFilter, filter_params
from excelrag.retrieval.index import Hit

# relaxed_order: with a selective filter, HNSW keeps scanning until it has k rows that pass
# (ADR-0004: without it a filter on 0.1 % of the rows returned 0 rows).
_EF_SEARCH = 100

_SQL = text(
    f"""
    SELECT id, workbook_id::text AS workbook_id, workbook_name, sheet, row_start, row_end, text,
           1 - (embedding <=> CAST(:vector AS vector)) AS score
    FROM chunks
    WHERE {FILTER_CLAUSE}
    ORDER BY embedding <=> CAST(:vector AS vector)
    LIMIT :k
    """  # noqa: S608 - FILTER_CLAUSE is a constant, every value is a bound parameter
).bindparams(
    bindparam("groups", type_=ARRAY(Text())),
    bindparam("workbook_ids", type_=ARRAY(UUID(as_uuid=True))),
)


def _literal(vector: Vector) -> str:
    return "[" + ",".join(repr(x) for x in vector) + "]"


class PostgresVectorIndex:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def search(self, vector: Vector, search_filter: SearchFilter, k: int) -> list[Hit]:
        params = {**filter_params(search_filter), "vector": _literal(vector), "k": k}
        async with self._sessions() as session, session.begin():
            await session.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))
            await session.execute(text(f"SET LOCAL hnsw.ef_search = {_EF_SEARCH}"))
            rows = (await session.execute(_SQL, params)).mappings().all()
        return [_hit(row) for row in rows]


def _hit(row: RowMapping) -> Hit:
    return Hit(
        chunk_id=row["id"],
        workbook_id=row["workbook_id"],
        workbook_name=row["workbook_name"],
        sheet=row["sheet"],
        row_start=row["row_start"],
        row_end=row["row_end"],
        text=row["text"],
        score=float(row["score"]),
    )
