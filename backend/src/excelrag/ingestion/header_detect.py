from collections.abc import Sequence
from datetime import date
from itertools import pairwise

from openpyxl.utils import get_column_letter
from pydantic import BaseModel

from excelrag.ingestion.cell_value import CellValue

_CANDIDATE_ROWS = 10  # the header is looked for in the first 10 rows
_ROWS_BELOW = 3  # how many rows below a candidate we look at to see a change of type
_JOIN = " › "

Rows = Sequence[Sequence[CellValue]]


class Header(BaseModel):
    first_row: int  # Excel row numbers (1-based)
    last_row: int  # the same as first_row, or one more for a two-row header
    names: list[str]
    confidence: float  # 0 to 1: how much the best row looks like a header


def _blank(value: CellValue) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _is_number(value: CellValue) -> bool:
    return isinstance(value, int | float | date) and not isinstance(value, bool)


def _type_change(rows: Rows, index: int) -> float:
    """Share of the text cells in this row that have a number or date somewhere below them."""
    text_columns = [c for c, v in enumerate(rows[index]) if isinstance(v, str) and v.strip()]
    if not text_columns:
        return 0.0
    below = rows[index + 1 : index + 1 + _ROWS_BELOW]
    changed = sum(any(c < len(row) and _is_number(row[c]) for row in below) for c in text_columns)
    return changed / len(text_columns)


def _score(rows: Rows, index: int, width: int) -> float:
    filled = [v for v in rows[index] if not _blank(v)]
    if not filled:
        return 0.0
    text_share = sum(isinstance(v, str) for v in filled) / len(filled)
    fill = len(filled) / width
    unique = len({str(v).strip().casefold() for v in filled}) / len(filled)
    no_numbers = 0.0 if any(_is_number(v) for v in filled) else 1.0
    return (
        0.25 * text_share
        + 0.25 * fill
        + 0.20 * unique
        + 0.15 * no_numbers
        + 0.15 * _type_change(rows, index)
    )


def _has_span(row: Sequence[CellValue]) -> bool:
    """A value repeated side by side: the sign of a merged group cell."""
    return any(not _blank(a) and a == b for a, b in pairwise(row))


def _all_text(row: Sequence[CellValue]) -> bool:
    filled = [v for v in row if not _blank(v)]
    return bool(filled) and all(isinstance(v, str) for v in filled)


def _header_span(rows: Rows, best: int) -> tuple[int, int]:
    """First and last row index of the header. A group row (with a merged cell) sits either
    just above the best row (`Invoice Details` over `Invoice Number`) or just below it."""
    if best + 1 < len(rows) and _has_span(rows[best]) and _all_text(rows[best + 1]):
        return best, best + 1
    if best > 0 and _has_span(rows[best - 1]) and _all_text(rows[best - 1]):
        return best - 1, best
    return best, best


def _join(parts: list[str]) -> str:
    distinct = [p for i, p in enumerate(parts) if p and p not in parts[:i]]
    return _JOIN.join(distinct)


def _stable_names(names: list[str], first_col: int) -> list[str]:
    result: list[str] = []
    seen: dict[str, int] = {}
    for offset, name in enumerate(names):
        label = name or f"col_{get_column_letter(first_col + offset)}"
        seen[label] = seen.get(label, 0) + 1
        result.append(label if seen[label] == 1 else f"{label}_{seen[label]}")
    return result


def detect_header(rows: Rows, *, first_row: int = 1, first_col: int = 1) -> Header:
    """Find the header. `first_row` and `first_col` are the Excel position of rows[0][0]."""
    candidates = min(len(rows), _CANDIDATE_ROWS)
    width = max(len(rows[r]) for r in range(candidates)) if candidates else 1
    scores = [_score(rows, i, width) for i in range(candidates)]
    best = scores.index(max(scores))  # a tie goes to the earlier row
    top, last = _header_span(rows, best)
    columns = range(width)
    names = [
        _join(
            [
                "" if (c >= len(rows[r]) or _blank(rows[r][c])) else str(rows[r][c]).strip()
                for r in range(top, last + 1)
            ]
        )
        for c in columns
    ]
    return Header(
        first_row=first_row + top,
        last_row=first_row + last,
        names=_stable_names(names, first_col),
        confidence=scores[best],
    )
