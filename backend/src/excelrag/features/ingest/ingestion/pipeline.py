from collections.abc import Sequence
from pathlib import Path

from openpyxl.utils import get_column_letter

from excelrag.core.errors import InvalidDateError
from excelrag.features.ingest.ingestion.header_detect import detect_header
from excelrag.features.ingest.ingestion.models import (
    ParsedCell,
    ParsedRow,
    ParsedSheet,
    ParsedTable,
    ParsedValue,
    ParsedWorkbook,
    ParseOptions,
)
from excelrag.features.ingest.ingestion.profiler import (
    ColumnProfile,
    JoinHint,
    find_join_hints,
    profile_table,
)
from excelrag.features.ingest.ingestion.reader import RawCell, RawSheet, read_raw_sheets
from excelrag.features.ingest.ingestion.segmenter import TableRegion, segment_tables
from excelrag.formats.cell_value import CellValue
from excelrag.formats.dates import parse_date_column
from excelrag.formats.display import display_value
from excelrag.formats.identifiers import CODE_COLUMNS, is_valid_gstin
from excelrag.formats.numbers_inr import to_decimal

_LOW_HEADER_CONFIDENCE = 0.6

_Converted = tuple[ParsedValue, list[str]]  # the typed value, and flags for that cell


def _convert_column(
    column: ColumnProfile, values: Sequence[CellValue], is_total: Sequence[bool]
) -> list[_Converted]:
    """Typed values for one column. A totals row is left as it is: its label ("Total") is not
    data, and it must not break the conversion of the rows above it."""
    data = iter(
        _convert_data(column, [v for v, total in zip(values, is_total, strict=True) if not total])
    )
    return [(v, []) if total else next(data) for v, total in zip(values, is_total, strict=True)]


def _convert_data(column: ColumnProfile, values: Sequence[CellValue]) -> list[_Converted]:
    if column.canonical in CODE_COLUMNS:
        return [(v, []) for v in values]  # codes stay exactly as written
    if column.dtype == "number":
        return [(d if (d := to_decimal(v)) is not None else v, []) for v in values]
    if column.dtype == "date" or column.canonical == "date":
        try:
            parsed = parse_date_column(values)
        except InvalidDateError:
            return [(v, []) for v in values]  # not a clean date column: keep what was typed
        ambiguous = ["date_ambiguous"] if parsed.ambiguous else []
        return [
            (d if d is not None else v, ambiguous if isinstance(v, str) and d is not None else [])
            for d, v in zip(parsed.dates, values, strict=True)
        ]
    return [(v, []) for v in values]


def _cell(raw: RawCell, column: ColumnProfile, converted: _Converted, is_total: bool) -> ParsedCell:
    value, extra = converted
    shown = display_value(raw.value, raw.number_format)
    flags = [*raw.flags, *extra]
    if shown.approximated:
        flags.append("display_approximated")
    gstin = raw.value
    if column.canonical == "gstin" and isinstance(gstin, str) and gstin.strip() and not is_total:
        flags += [] if is_valid_gstin(gstin) else ["invalid_gstin"]
    return ParsedCell(display=shown.text, value=value, flags=flags)


def _table_name(sheet: str, region: TableRegion, first_row: int) -> str:
    first, last = get_column_letter(region.first_col), get_column_letter(region.last_col)
    return f"{sheet}!{first}{first_row}:{last}{region.last_row}"


def _preamble_title(raw: RawSheet, region: TableRegion, header_first_row: int) -> str | None:
    """Lines above the header that hold one text cell (company, account, period): the title.
    The copies of a merged cell are not counted, so a merged line is still one cell."""
    lines = []
    for row in raw.rows[region.first_row - 1 : header_first_row - 1]:
        filled = [
            str(c.value).strip()
            for c in row[region.first_col - 1 : region.last_col]
            if not c.merged_copy and c.value is not None and str(c.value).strip()
        ]
        if len(filled) == 1:
            lines.append(filled[0])
    return " / ".join(lines) or None


def _parse_table(raw: RawSheet, region: TableRegion) -> ParsedTable:
    columns = slice(region.first_col - 1, region.last_col)
    block = [
        [cell.value for cell in row[columns]]
        for row in raw.rows[region.first_row - 1 : region.last_row]
    ]
    header = detect_header(block, first_row=region.first_row, first_col=region.first_col)
    row_numbers = range(header.last_row + 1, region.last_row + 1)
    raw_rows = [raw.rows[r - 1][columns] for r in row_numbers]
    values = [[cell.value for cell in row] for row in raw_rows]
    name = _table_name(raw.name, region, header.first_row)
    # Totals rows stay in the table, but are left out of the statistics.
    counted = [v for r, v in zip(row_numbers, values, strict=True) if r not in region.totals_rows]
    card = profile_table(name, header.names, counted)
    total_flags = [r in region.totals_rows for r in row_numbers]
    converted = [
        _convert_column(c, [row[i] for row in values], total_flags)
        for i, c in enumerate(card.columns)
    ]
    rows = [
        ParsedRow(
            row_number=number,
            is_total_row=number in region.totals_rows,
            cells=[
                _cell(cell, card.columns[i], converted[i][r], total_flags[r])
                for i, cell in enumerate(row)
            ],
        )
        for r, (number, row) in enumerate(zip(row_numbers, raw_rows, strict=True))
    ]
    low = header.confidence < _LOW_HEADER_CONFIDENCE
    return ParsedTable(
        name=name,
        title=region.title or _preamble_title(raw, region, header.first_row),
        first_col=region.first_col,
        last_col=region.last_col,
        header=header,
        schema_card=card,
        rows=rows,
        flags=["low_header_confidence"] if low else [],
    )


def _parse_sheet(raw: RawSheet) -> ParsedSheet:
    # Tables are found from the shape of the sheet, so a merged title is one cell, not eight.
    grid = [[None if cell.merged_copy else cell.value for cell in row] for row in raw.rows]
    tables = [_parse_table(raw, region) for region in segment_tables(grid)]
    return ParsedSheet(name=raw.name, hidden=raw.hidden, tables=tables)


def _join_hints(sheets: Sequence[ParsedSheet]) -> list[JoinHint]:
    tables = {
        t.name: (
            t.header.names,
            [
                [c.value if isinstance(c.value, str) else None for c in row.cells]
                for row in t.rows
                if not row.is_total_row
            ],
        )
        for sheet in sheets
        for t in sheet.tables
    }
    return find_join_hints(tables)


def parse_workbook(path: Path, options: ParseOptions | None = None) -> ParsedWorkbook:
    """A messy workbook in, a clean `ParsedWorkbook` out. No database, no model."""
    options = options or ParseOptions()
    sheets = [_parse_sheet(raw) for raw in read_raw_sheets(path, options.limits)]
    return ParsedWorkbook(file_name=path.name, sheets=sheets, join_hints=_join_hints(sheets))
