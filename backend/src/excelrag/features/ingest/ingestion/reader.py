import csv
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel
from python_calamine import CalamineWorkbook, SheetVisibleEnum

from excelrag.core.errors import TooManyCellsError
from excelrag.features.ingest.ingestion.limits import IngestionLimits, check_file
from excelrag.features.ingest.ingestion.merged_cells import expand_merged_cells
from excelrag.formats.cell_value import CellValue

_CSV_DELIMITERS = ",;\t|"
_SNIFF_CHARS = 4096


class RawCell(BaseModel):
    """One cell as the file stores it: the cached value, its number format and flags."""

    value: CellValue
    number_format: str = "General"
    # merged | hidden | has_formula | value_missing_formula
    flags: list[str] = []
    # True for the cells a merged range covers, except its top-left cell. Their value is a copy.
    merged_copy: bool = False


class RawSheet(BaseModel):
    name: str
    hidden: bool
    rows: list[list[RawCell]]  # rectangular: rows[r - 1][c - 1] is Excel cell (r, c)


def _check_cell_count(name: str, rows: int, columns: int, limits: IngestionLimits) -> None:
    if rows * columns > limits.max_cells_per_sheet:
        raise TooManyCellsError(f"sheet {name!r} has {rows * columns} cells")


def _hidden_columns(sheet: Worksheet) -> set[int]:
    hidden: set[int] = set()
    for key, dimension in sheet.column_dimensions.items():
        if dimension.hidden:
            start = dimension.min or column_index_from_string(key)
            hidden.update(range(start, min(dimension.max or start, sheet.max_column) + 1))
    return hidden


def _xlsx_sheet(values: Worksheet, formulas: Worksheet, limits: IngestionLimits) -> RawSheet:
    _check_cell_count(values.title, values.max_row, values.max_column, limits)
    merged = expand_merged_cells(values)
    hidden_columns = _hidden_columns(values)
    rows: list[list[RawCell]] = []
    for r in range(1, values.max_row + 1):
        row_hidden = bool(values.row_dimensions[r].hidden)
        row: list[RawCell] = []
        for c in range(1, values.max_column + 1):
            cell, value, flags = values.cell(r, c), values.cell(r, c).value, []
            copy = (r, c) in merged and merged[(r, c)].origin != (r, c)
            if (r, c) in merged:
                value = merged[(r, c)].value
                flags.append("merged")
            if formulas.cell(r, c).data_type == "f":
                flags.append("has_formula")
                if value is None:
                    flags.append("value_missing_formula")  # no cached result: never invent one
            if row_hidden or c in hidden_columns:
                flags.append("hidden")
            row.append(
                RawCell(
                    value=value, number_format=cell.number_format, flags=flags, merged_copy=copy
                )
            )
        rows.append(row)
    return RawSheet(name=values.title, hidden=values.sheet_state != "visible", rows=rows)


def _read_xlsx(path: Path, limits: IngestionLimits) -> list[RawSheet]:
    cached = load_workbook(path, data_only=True)
    with_formulas = load_workbook(path, data_only=False)
    return [_xlsx_sheet(sheet, with_formulas[sheet.title], limits) for sheet in cached.worksheets]


def _read_csv(path: Path, limits: IngestionLimits) -> list[RawSheet]:
    text = path.read_text(encoding="utf-8-sig")
    try:
        delimiter = csv.Sniffer().sniff(text[:_SNIFF_CHARS], delimiters=_CSV_DELIMITERS).delimiter
    except csv.Error:
        delimiter = ","
    table = list(csv.reader(text.splitlines(), delimiter=delimiter))
    width = max((len(row) for row in table), default=0)
    _check_cell_count(path.stem, len(table), width, limits)
    rows = [
        [RawCell(value=(row[c] if c < len(row) and row[c] != "" else None)) for c in range(width)]
        for row in table
    ]
    return [RawSheet(name=path.stem, hidden=False, rows=rows)]


def read_with_calamine(path: Path, limits: IngestionLimits | None = None) -> list[RawSheet]:
    """Values only: calamine gives no number formats, merged ranges or hidden rows."""
    limits = limits or IngestionLimits()
    book = CalamineWorkbook.from_path(str(path))
    sheets = []
    for meta in book.sheets_metadata:
        table = book.get_sheet_by_name(meta.name).to_python()
        width = max((len(row) for row in table), default=0)
        _check_cell_count(meta.name, len(table), width, limits)
        rows = [
            [
                RawCell(value=(row[c] if c < len(row) and row[c] != "" else None))
                for c in range(width)
            ]
            for row in table
        ]
        sheets.append(
            RawSheet(name=meta.name, hidden=meta.visible != SheetVisibleEnum.Visible, rows=rows)
        )
    return sheets


def read_raw_sheets(path: Path, limits: IngestionLimits) -> list[RawSheet]:
    """Check the file against the limits, then read its sheets. Nothing is interpreted here."""
    check_file(path, limits)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _read_csv(path, limits)
    if suffix == ".xls":
        return read_with_calamine(path, limits)
    return _read_xlsx(path, limits)
