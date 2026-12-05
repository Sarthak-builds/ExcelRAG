import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import duckdb
from pydantic import BaseModel

from excelrag.ingestion.models import ParsedCell, ParsedTable, ParsedWorkbook

# One Parquet file per table (ADR-0002): typed values for the SQL tool. Chunk text keeps the
# displayed value; here the typed value is kept. Money is DECIMAL, never float (CLAUDE.md §8).
ROW_COLUMN = "_row"  # the Excel row number (1-based), for citations
_SQL_TYPES = {
    "number": "DECIMAL(28,6)",
    "date": "DATE",
    "bool": "BOOLEAN",
}
_UNSAFE = re.compile(r"[^a-z0-9]+")


class SnapshotColumn(BaseModel):
    name: str  # the name in SQL
    raw: str  # the header as written in the file
    canonical: str | None
    dtype: str  # text | number | date | bool
    examples: list[str] = []  # the most common values (or a few examples), for the model
    min: str | None = None
    max: str | None = None


class TableSnapshot(BaseModel):
    view_name: str
    sheet: str
    table_id: str
    parquet_path: str
    n_rows: int
    columns: list[SnapshotColumn]


def slug(text: str) -> str:
    """A lowercase word of letters, digits and `_`. Empty when nothing safe is left."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return _UNSAFE.sub("_", ascii_text.lower()).strip("_")


def _unique(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    result: list[str] = []
    for name in names:
        seen[name] = seen.get(name, 0) + 1
        result.append(name if seen[name] == 1 else f"{name}_{seen[name]}")
    return result


def _columns(table: ParsedTable) -> list[SnapshotColumn]:
    cards = table.schema_card.columns
    base = [
        c.canonical or slug(c.raw_name) or f"col_{number}"
        for number, c in enumerate(cards, start=1)
    ]
    return [
        SnapshotColumn(
            name=name,
            raw=card.raw_name,
            canonical=card.canonical,
            dtype=card.dtype if card.dtype in _SQL_TYPES else "text",
            examples=[v.value for v in card.top_values] or card.examples,
            min=card.min,
            max=card.max,
        )
        for name, card in zip(_unique(base), cards, strict=True)
    ]


def _typed(cell: ParsedCell, dtype: str) -> object:
    value = cell.value
    if dtype == "number":
        try:
            return None if value is None or isinstance(value, bool | str) else Decimal(str(value))
        except InvalidOperation:
            return None
    if dtype == "date":
        return (
            value.date()
            if isinstance(value, datetime)
            else value
            if isinstance(value, date)
            else None
        )
    if dtype == "bool":
        return value if isinstance(value, bool) else None
    return cell.display or None


def _write(table: ParsedTable, columns: list[SnapshotColumn], path: Path) -> int:
    rows = [r for r in table.rows if not r.is_total_row]
    connection = duckdb.connect()
    definition = ", ".join(f'"{c.name}" {_SQL_TYPES.get(c.dtype, "VARCHAR")}' for c in columns)
    connection.execute(f'CREATE TABLE t ({definition}, "{ROW_COLUMN}" BIGINT)')
    marks = ", ".join("?" for _ in range(len(columns) + 1))
    connection.executemany(
        f"INSERT INTO t VALUES ({marks})",  # noqa: S608 - only `?` marks
        [
            [_typed(cell, column.dtype) for cell, column in zip(row.cells, columns, strict=False)]
            + [row.row_number]
            for row in rows
        ],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    quoted = path.as_posix().replace("'", "''")
    connection.execute(f"COPY t TO '{quoted}' (FORMAT parquet)")
    connection.close()
    return len(rows)


def build_snapshots(
    workbook: ParsedWorkbook, out_dir: Path, *, include_hidden: bool = False
) -> list[TableSnapshot]:
    """Write a Parquet file for every table. Totals rows are left out so `SUM` is not doubled."""
    stem = slug(Path(workbook.file_name).stem)
    snapshots: list[TableSnapshot] = []
    for sheet in workbook.sheets:
        if sheet.hidden and not include_hidden:
            continue
        for number, table in enumerate(sheet.tables, start=1):
            suffix = "" if len(sheet.tables) == 1 else f"_t{number}"
            view = f"{stem}__{slug(sheet.name) or 'sheet'}{suffix}"
            path = out_dir / f"{view}.parquet"
            columns = _columns(table)
            snapshots.append(
                TableSnapshot(
                    view_name=view,
                    sheet=sheet.name,
                    table_id=f"t{number}",
                    parquet_path=str(path),
                    n_rows=_write(table, columns, path),
                    columns=columns,
                )
            )
    return snapshots
