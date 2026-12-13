from excelrag.features.ingest.ingestion.models import ParsedCell, ParsedRow, ParsedTable
from excelrag.formats.columns_i18n import map_column

# An empty tax cell is information ("no IGST on this invoice") only when the rest of the row shows
# the row is complete. Elsewhere an empty cell means nothing, so it is left out.
_NO_VALUE = "—"
_TAX = {"cgst", "sgst", "igst"}


def column_line(table: ParsedTable) -> str:
    return "Columns: " + " | ".join(table.header.names)


def _canonicals(table: ParsedTable) -> list[str | None]:
    return [map_column(name).canonical for name in table.header.names]


def _visible(cell: ParsedCell, include_hidden: bool) -> bool:
    return include_hidden or "hidden" not in cell.flags


def _filled(cell: ParsedCell) -> bool:
    return cell.display.strip() != ""


def _row_is_complete(cells: list[ParsedCell], canonicals: list[str | None]) -> bool:
    """True when some other tax cell or the total has a value."""
    return any(
        _filled(cell)
        for cell, name in zip(cells, canonicals, strict=False)
        if name in _TAX | {"total"}
    )


def row_parts(table: ParsedTable, row: ParsedRow, include_hidden: bool = False) -> list[str]:
    """The `name: value` parts of a row. Empty when every filled cell is hidden."""
    canonicals = _canonicals(table)
    complete = _row_is_complete(row.cells, canonicals)
    if not any(_filled(c) for c in row.cells if _visible(c, include_hidden)):
        return []
    parts: list[str] = []
    for name, canonical, cell in zip(table.header.names, canonicals, row.cells, strict=False):
        if not _visible(cell, include_hidden):
            continue
        if _filled(cell):
            parts.append(f"{name}: {cell.display}")
        elif canonical in _TAX and complete:
            parts.append(f"{name}: {_NO_VALUE}")
    return parts


def row_label(row: ParsedRow, part: tuple[int, int] | None = None) -> str:
    """`Row 12`, `Row 12 [total]` or `Row 12 (part 1/2)`: the label before the cells."""
    mark = " [total]" if row.is_total_row else ""
    split = f" (part {part[0]}/{part[1]})" if part else ""
    return f"Row {row.row_number}{mark}{split}"


def render_row(table: ParsedTable, row: ParsedRow, include_hidden: bool = False) -> str | None:
    """One `key: value` line for a row, or None when every filled cell is hidden."""
    parts = row_parts(table, row, include_hidden)
    return f"{row_label(row)}: " + " | ".join(parts) if parts else None
