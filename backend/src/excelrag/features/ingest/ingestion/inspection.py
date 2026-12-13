from collections import Counter

from excelrag.features.ingest.ingestion.models import ParsedTable, ParsedWorkbook
from excelrag.features.ingest.ingestion.profiler import ColumnProfile


def _column_line(column: ColumnProfile) -> str:
    canonical = column.canonical or "(unmapped)"
    parts = [f"{column.raw_name} -> {canonical} [{column.lang}]", f"{column.dtype}"]
    parts.append(f"{column.null_pct:.0f}% empty")
    if column.min is not None:
        parts.append(f"{column.min}..{column.max}")
    if column.examples:
        parts.append("e.g. " + ", ".join(column.examples))
    return "      " + " | ".join(parts)


def _table_lines(table: ParsedTable) -> list[str]:
    head = f"  Table {table.name}"
    if table.title:
        head += f' (title "{table.title}")'
    header = table.header
    lines = [
        head,
        f"    header rows {header.first_row}-{header.last_row},"
        f" confidence {header.confidence:.2f}, {table.schema_card.row_count} data rows",
    ]
    totals = [r.row_number for r in table.rows if r.is_total_row]
    if totals:
        lines.append(f"    totals rows: {totals}")
    if table.flags:
        lines.append(f"    table flags: {', '.join(table.flags)}")
    lines.append("    columns:")
    lines += [_column_line(c) for c in table.schema_card.columns]
    if table.schema_card.candidate_keys:
        lines.append(f"    key candidates: {', '.join(table.schema_card.candidate_keys)}")
    flags = Counter(f for row in table.rows for cell in row.cells for f in cell.flags)
    if flags:
        lines.append("    cell flags: " + ", ".join(f"{k} x{v}" for k, v in sorted(flags.items())))
    return lines


def render_inspection(workbook: ParsedWorkbook) -> str:
    """Schema cards as plain text. The same input always gives the same text (for snapshots)."""
    lines = [f"Workbook: {workbook.file_name}"]
    for sheet in workbook.sheets:
        lines.append(f'Sheet "{sheet.name}"' + (" (hidden)" if sheet.hidden else ""))
        for table in sheet.tables:
            lines += _table_lines(table)
    if workbook.join_hints:
        lines.append("Join hints:")
        lines += [
            f"  {h.left} ~ {h.right} on {h.canonical} (overlap {h.overlap:.2f})"
            for h in workbook.join_hints
        ]
    return "\n".join(lines) + "\n"
