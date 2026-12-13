from collections.abc import Sequence

from excelrag.core.fencing import attribute, escape_tag
from excelrag.db.snapshot_column import SnapshotColumn
from excelrag.features.query.sql.catalog import TableInfo

_EXAMPLES = 5


def _column(column: SnapshotColumn) -> str:
    parts = [f'{column.name} ({column.dtype}, header "{attribute(column.raw)}")']
    if column.examples:
        parts.append(
            "values: " + ", ".join(escape_tag(e, "table") for e in column.examples[:_EXAMPLES])
        )
    if column.min is not None and column.max is not None and column.dtype in ("number", "date"):
        parts.append(
            f"range {escape_tag(column.min, 'table')} to {escape_tag(column.max, 'table')}"
        )
    return "  - " + "; ".join(parts)


def schema_context(tables: Sequence[TableInfo]) -> str:
    """The model's only view of the data: the tables this user may read, nothing else."""
    if not tables:
        return "(There are no tables you can query.)"
    blocks = []
    for table in tables:
        head = (
            f'<table view="{attribute(table.view_name)}" '
            f'workbook="{attribute(table.workbook_name)}" sheet="{attribute(table.sheet)}" '
            f'version="{table.version}" rows="{table.n_rows}">'
        )
        columns = "\n".join(_column(c) for c in table.columns)
        blocks.append(f"{head}\n  - _row (integer, the Excel row number)\n{columns}\n</table>")
    return "\n".join(blocks)
