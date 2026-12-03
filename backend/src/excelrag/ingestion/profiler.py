from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from itertools import combinations
from typing import Literal

from pydantic import BaseModel

from excelrag.core.errors import InvalidDateError
from excelrag.ingestion.cell_value import CellValue
from excelrag.ingestion.normalize.columns_i18n import map_column
from excelrag.ingestion.normalize.dates import parse_date
from excelrag.ingestion.normalize.identifiers import CODE_COLUMNS
from excelrag.ingestion.normalize.numbers_inr import to_decimal

Rows = Sequence[Sequence[CellValue]]
Dtype = Literal["text", "number", "date", "bool", "mixed", "empty"]

_LOW_CARDINALITY = 20  # up to this many distinct values: list the most common ones
_TOP_K = 5
_EXAMPLES = 3
_DOMINANT_SHARE = 0.9  # a column has a type when this share of its values has it
_MIN_JOIN_OVERLAP = 0.5


class ValueCount(BaseModel):
    value: str
    count: int


class ColumnProfile(BaseModel):
    raw_name: str
    canonical: str | None
    lang: Literal["hi", "en", "mixed"]
    dtype: Dtype
    null_pct: float  # 0 to 100
    min: str | None
    max: str | None
    top_values: list[ValueCount]
    examples: list[str]


class SchemaCard(BaseModel):
    name: str
    row_count: int
    columns: list[ColumnProfile]
    candidate_keys: list[str]  # columns with no empty cell and no repeated value


class JoinHint(BaseModel):
    left: str
    right: str
    canonical: str
    overlap: float  # shared distinct values, as a share of the smaller table's values


def _blank(value: CellValue) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _as_date(value: CellValue) -> date | None:
    """A date, or None. Text is read day-first, as the Indian default (the column vote is later)."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return parse_date(value)
        except InvalidDateError:
            return None
    return None


def _kind(value: CellValue) -> Dtype:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, date):  # datetime is a date too
        return "date"
    if to_decimal(value) is not None:
        return "number"
    return "date" if _as_date(value) is not None else "text"


def _dtype(values: Sequence[CellValue]) -> Dtype:
    kinds = Counter(_kind(v) for v in values)
    if not kinds:
        return "empty"
    kind, count = kinds.most_common(1)[0]
    return kind if count / len(values) >= _DOMINANT_SHARE else "mixed"


def _text(value: CellValue) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()  # a day, not a time: the cells are dates
    return value.isoformat() if isinstance(value, date) else str(value).strip()


def _range(values: Sequence[CellValue], dtype: Dtype) -> tuple[str | None, str | None]:
    if dtype == "number":
        numbers = [n for v in values if (n := to_decimal(v)) is not None]
        return str(min(numbers)), str(max(numbers))
    if dtype == "date":
        days = [d for v in values if (d := _as_date(v)) is not None]
        return min(days).isoformat(), max(days).isoformat()
    return None, None


def _profile_column(name: str, values: Sequence[CellValue], total: int) -> ColumnProfile:
    filled = [v for v in values if not _blank(v)]
    mapping = map_column(name)
    dtype = _dtype(filled)
    if mapping.canonical in CODE_COLUMNS and dtype in {"number", "date", "mixed"}:
        dtype = "text"  # a code stays a code, even when it looks like a number
    low, high = _range(filled, dtype)
    counts = Counter(_text(v) for v in filled)
    return ColumnProfile(
        raw_name=name,
        canonical=mapping.canonical,
        lang=mapping.lang,
        dtype=dtype,
        null_pct=100.0 * (total - len(filled)) / total if total else 0.0,
        min=low,
        max=high,
        top_values=(
            [ValueCount(value=v, count=c) for v, c in counts.most_common(_TOP_K)]
            if len(counts) <= _LOW_CARDINALITY
            else []
        ),
        examples=list(dict.fromkeys(_text(v) for v in filled))[:_EXAMPLES],
    )


def _column(rows: Rows, index: int) -> list[CellValue]:
    return [row[index] if index < len(row) else None for row in rows]


def profile_table(name: str, names: Sequence[str], rows: Rows) -> SchemaCard:
    """`rows` are the data rows only, below the header."""
    columns = [_profile_column(n, _column(rows, i), len(rows)) for i, n in enumerate(names)]
    keys = [
        c.raw_name
        for i, c in enumerate(columns)
        if len(rows) >= 2
        and c.null_pct == 0
        and len({_text(v) for v in _column(rows, i)}) == len(rows)
    ]
    return SchemaCard(name=name, row_count=len(rows), columns=columns, candidate_keys=keys)


def _code_values(names: Sequence[str], rows: Rows) -> dict[str, set[str]]:
    """canonical column -> distinct values, for text columns that have a canonical name."""
    found: dict[str, set[str]] = {}
    for i, raw in enumerate(names):
        canonical = map_column(raw).canonical
        values = [v for v in _column(rows, i) if not _blank(v)]
        if canonical and _dtype(values) == "text":
            found[canonical] = {_text(v).casefold() for v in values}
    return found


def find_join_hints(tables: Mapping[str, tuple[Sequence[str], Rows]]) -> list[JoinHint]:
    """Two tables may join where a canonical text column holds mostly the same values."""
    codes = {name: _code_values(names, rows) for name, (names, rows) in tables.items()}
    hints: list[JoinHint] = []
    for left, right in combinations(codes, 2):
        for canonical in codes[left].keys() & codes[right].keys():
            a, b = codes[left][canonical], codes[right][canonical]
            overlap = len(a & b) / min(len(a), len(b))
            if overlap >= _MIN_JOIN_OVERLAP:
                hints.append(JoinHint(left=left, right=right, canonical=canonical, overlap=overlap))
    return hints
