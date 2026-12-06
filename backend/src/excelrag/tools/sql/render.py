from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from excelrag.ingestion.normalize.numbers_inr import group_indian
from excelrag.tools.sql.executor import SqlResult

# The SQL result as text for the prompt (spec 06, decision 12). Each amount appears exact and in
# Indian grouping; the verifier reads both forms as the same number.
_MAX_ROWS_SHOWN = 50


def _indian(digits_text: str) -> str:
    sign = "-" if digits_text.startswith("-") else ""
    whole, _, fraction = digits_text.lstrip("-").partition(".")
    return f"{sign}{group_indian(whole)}" + (f".{fraction}" if fraction else "")


def render_value(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, Decimal | int):
        exact = format(Decimal(value).normalize(), "f")
        grouped = _indian(exact)
        return exact if grouped == exact else f"{exact} ({grouped})"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _ranges(rows: Sequence[int]) -> str:
    parts: list[str] = []
    start = previous = rows[0]
    for row in [*rows[1:], None]:
        if row is not None and row == previous + 1:
            previous = row
            continue
        parts.append(str(start) if start == previous else f"{start}-{previous}")
        if row is not None:
            start = previous = row
    return ", ".join(parts)


def render_result(
    result: SqlResult, rows_by_view: Mapping[str, Sequence[int]], max_rows: int = _MAX_ROWS_SHOWN
) -> str:
    lines = [f"SQL: {result.sql}"]
    for view, rows in rows_by_view.items():
        if rows:
            lines.append(f"{view}: rows {_ranges(rows)} ({len(rows)} rows)")
    shown = result.rows[:max_rows]
    if len(result.rows) > max_rows:
        lines.append(f"Result: first {max_rows} of {len(result.rows)} rows")
    if result.truncated:
        lines.append("Result: more rows exist than the limit allows")
    lines.append("RESULT")  # the verifier reads only what follows this line
    lines.append(" | ".join(result.columns))
    lines += [" | ".join(render_value(v) for v in row) for row in shown]
    return "\n".join(lines)
