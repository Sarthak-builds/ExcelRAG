from pathlib import Path

from pydantic import BaseModel
from sqlalchemy import Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import FILTER_CLAUSE, SearchFilter, filter_params
from excelrag.db.snapshot_column import SnapshotColumn
from excelrag.features.query.sql.table_path import resolve_table_path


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


# The same clause as both searches (access/rule.py): tenant, current version, groups.
_SQL = text(
    "SELECT view_name, workbook_name, version, sheet, table_id, parquet_path, n_rows, columns"  # noqa: S608 - FILTER_CLAUSE is a constant; values are bound
    f" FROM workbook_tables WHERE {FILTER_CLAUSE} ORDER BY view_name"
).bindparams(
    bindparam("groups", type_=ARRAY(Text())),
    bindparam("workbook_ids", type_=ARRAY(UUID(as_uuid=True))),
)


async def permitted_tables(
    sessions: async_sessionmaker[AsyncSession], search_filter: SearchFilter, tables_dir: Path
) -> list[TableInfo]:
    """Only these tables get a view. A table the user may not read has none (CLAUDE.md §10)."""
    async with sessions() as session:
        rows = (await session.execute(_SQL, filter_params(search_filter))).mappings().all()
    tables = [TableInfo.model_validate(dict(row)) for row in rows]
    # The stored path may come from another machine: point each table at this machine's file.
    return [
        t.model_copy(update={"parquet_path": str(resolve_table_path(t.parquet_path, tables_dir))})
        for t in tables
    ]
