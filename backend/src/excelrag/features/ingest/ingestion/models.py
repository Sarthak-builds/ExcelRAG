from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from excelrag.features.ingest.ingestion.header_detect import Header
from excelrag.features.ingest.ingestion.limits import IngestionLimits
from excelrag.features.ingest.ingestion.profiler import JoinHint, SchemaCard

ParsedValue = str | int | float | bool | date | datetime | Decimal | None


class ParseOptions(BaseModel):
    limits: IngestionLimits = IngestionLimits()


class ParsedCell(BaseModel):
    display: str  # what the user sees: citations quote this
    value: ParsedValue  # the typed value: calculations use this
    # merged | hidden | has_formula | value_missing_formula | display_approximated |
    # date_ambiguous | invalid_gstin
    flags: list[str] = []


class ParsedRow(BaseModel):
    row_number: int  # the Excel row (1-based)
    is_total_row: bool
    cells: list[ParsedCell]


class ParsedTable(BaseModel):
    name: str  # for example "Sales!A1:H201"
    title: str | None
    first_col: int
    last_col: int
    header: Header
    schema_card: SchemaCard
    rows: list[ParsedRow]  # data rows only, below the header
    flags: list[str] = []  # low_header_confidence


class ParsedSheet(BaseModel):
    name: str
    hidden: bool
    tables: list[ParsedTable]


class ParsedWorkbook(BaseModel):
    file_name: str
    sheets: list[ParsedSheet]
    join_hints: list[JoinHint]
