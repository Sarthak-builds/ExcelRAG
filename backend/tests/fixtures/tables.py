"""Parsed tables for chunking tests, made from rows through the real Phase 2 pipeline."""

from collections.abc import Sequence
from pathlib import Path

from openpyxl import Workbook

from excelrag.features.ingest.ingestion.models import ParsedTable, ParsedWorkbook
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from excelrag.formats.cell_value import CellValue


def workbook_from_rows(
    path: Path, header: Sequence[str], rows: Sequence[Sequence[CellValue]], sheet: str = "Sales"
) -> ParsedWorkbook:
    workbook = Workbook()
    active = workbook.active
    assert active is not None
    active.title = sheet
    active.append(list(header))
    for row in rows:
        active.append(list(row))
    file = path / "book.xlsx"
    workbook.save(file)
    return parse_workbook(file)


def table_from_rows(
    path: Path, header: Sequence[str], rows: Sequence[Sequence[CellValue]]
) -> ParsedTable:
    return workbook_from_rows(path, header, rows).sheets[0].tables[0]
