import re
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

from excelrag.ingestion.cell_value import CellValue

_MIN_BLANK_GAP = 2  # this many blank rows (or columns) in a row split two tables
# A totals row label: "Total", "Grand Total", "कुल", "Total (INR)". Not "Total Station Ltd".
_TOTALS_LABEL = re.compile(r"^\s*(grand\s+total|total|कुल\s+योग|कुल|योग)\s*(\(.*\))?\s*:?\s*$", re.I)

Rows = Sequence[Sequence[CellValue]]


class TableRegion(BaseModel):
    """A table's place in the sheet. Rows and columns are 1-based, as in Excel."""

    model_config = ConfigDict(frozen=True)

    first_row: int  # first row of the table itself (the header row), below the title
    last_row: int
    first_col: int
    last_col: int
    title: str | None
    title_row: int | None
    totals_rows: list[int]


def _is_blank(value: CellValue) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _filled_columns(rows: Rows, row: int) -> list[int]:
    """Columns (1-based) with a value in `row` (1-based)."""
    return [c for c, value in enumerate(rows[row - 1], start=1) if not _is_blank(value)]


def _groups(indexes: Sequence[int]) -> list[tuple[int, int]]:
    """Group sorted indexes into runs. A gap of 2 or more missing indexes starts a new run."""
    runs: list[tuple[int, int]] = []
    for index in indexes:
        if runs and index - runs[-1][1] <= _MIN_BLANK_GAP:
            runs[-1] = (runs[-1][0], index)
        else:
            runs.append((index, index))
    return runs


def _row_blocks(rows: Rows) -> list[tuple[int, int]]:
    filled = [r for r in range(1, len(rows) + 1) if _filled_columns(rows, r)]
    return _groups(filled)


def _column_groups(rows: Rows, first: int, last: int) -> list[tuple[int, int]]:
    columns = sorted({c for r in range(first, last + 1) for c in _filled_columns(rows, r)})
    return _groups(columns)


def _totals_rows(rows: Rows, first: int, last: int, first_col: int, last_col: int) -> list[int]:
    found = []
    for row in range(first, last + 1):
        cells = rows[row - 1][first_col - 1 : last_col]
        label = next((v for v in cells if not _is_blank(v)), None)
        if isinstance(label, str) and _TOTALS_LABEL.match(label):
            found.append(row)
    return found


def _lone_cell(rows: Rows, row: int) -> tuple[int, str] | None:
    """(column, text) when `row` holds exactly one non-empty cell, else None."""
    columns = _filled_columns(rows, row)
    return (columns[0], str(rows[row - 1][columns[0] - 1])) if len(columns) == 1 else None


def _drop_trailing_notes(rows: Rows, first: int, last: int) -> int:
    """Return the new last row: a lone cell set apart by a blank row at the end is a note."""
    while last > first and _lone_cell(rows, last) and not _filled_columns(rows, last - 1):
        last -= 1
        while last > first and not _filled_columns(rows, last):
            last -= 1
    return last


def segment_tables(rows: Rows) -> list[TableRegion]:
    tables: list[TableRegion] = []
    pending_title: tuple[int, int, str] | None = None  # (row, column, text) set apart by blanks
    for first, last in _row_blocks(rows):
        title = pending_title
        pending_title = None
        last = _drop_trailing_notes(rows, first, last) if first < last else last
        if first == last:
            if lone := _lone_cell(rows, first):
                pending_title = (first, lone[0], lone[1])
            continue  # a one-row block is a title or a note, never a table
        if (lone := _lone_cell(rows, first)) and len(_filled_columns(rows, first + 1)) >= 2:
            title = (first, lone[0], lone[1])
            first += 1
        for first_col, last_col in _column_groups(rows, first, last):
            attached = title if title and first_col <= title[1] <= last_col else None
            tables.append(
                TableRegion(
                    first_row=first,
                    last_row=last,
                    first_col=first_col,
                    last_col=last_col,
                    title=attached[2] if attached else None,
                    title_row=attached[0] if attached else None,
                    totals_rows=_totals_rows(rows, first, last, first_col, last_col),
                )
            )
    return tables
