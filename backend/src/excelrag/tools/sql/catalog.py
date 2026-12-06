from pydantic import BaseModel
from sqlalchemy import Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.ingestion.snapshot import SnapshotColumn
from excelrag.retrieval.filters import FILTER_CLAUSE, SearchFilter, filter_params


class TableInfo(BaseModel):
    """A table the user may query: one Parquet snapshot and what the model may know about it."""

    view_name: str
    workbook_name: str
    version: int
    sheet: str
    table_id: str
    parquet_path: str
    n_rows: int
    columns: list[SnapshotColumn]


# The same clause as both searches (retrieval/filters.py): tenant, current version, groups.
_SQL = text(
    "SELECT view_name, workbook_name, version, sheet, table_id, parquet_path, n_rows, columns"  # noqa: S608 - FILTER_CLAUSE is a constant; values are bound
    f" FROM workbook_tables WHERE {FILTER_CLAUSE} ORDER BY view_name"
).bindparams(
    bindparam("groups", type_=ARRAY(Text())),
    bindparam("workbook_ids", type_=ARRAY(UUID(as_uuid=True))),
)


async def permitted_tables(
    sessions: async_sessionmaker[AsyncSession], search_filter: SearchFilter
) -> list[TableInfo]:
    """Only these tables get a view. A table the user may not read has none (CLAUDE.md §10)."""
    async with sessions() as session:
        rows = (await session.execute(_SQL, filter_params(search_filter))).mappings().all()
    return [TableInfo.model_validate(dict(row)) for row in rows]
