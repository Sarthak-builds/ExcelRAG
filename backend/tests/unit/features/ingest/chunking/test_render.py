from pathlib import Path

from excelrag.features.ingest.chunking.render import column_line, render_row
from tests.fixtures.tables import table_from_rows

TAX_HEADER = ["Invoice No", "Customer", "CGST", "SGST", "IGST", "Total"]


def test_render_row_gives_key_value_line_with_excel_row_number(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 10], ["Nut", 20]])
    assert render_row(table, table.rows[1]) == "Row 3: Item: Nut | Qty: 20"


def test_render_row_omits_empty_cells_when_column_is_not_tax(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Note", "Qty"], [["Bolt", None, 10]])
    assert render_row(table, table.rows[0]) == "Row 2: Item: Bolt | Qty: 10"


def test_render_row_marks_empty_tax_cell_when_other_tax_cells_are_filled(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, TAX_HEADER, [["INV/1", "Sharma", 90, 90, None, 1180]])
    assert "IGST: —" in (render_row(table, table.rows[0]) or "")


def test_render_row_keeps_unknown_empty_when_row_has_no_tax_values(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, TAX_HEADER, [["INV/1", "Sharma", None, None, None, None]])
    assert "—" not in (render_row(table, table.rows[0]) or "")


def test_render_row_uses_display_value_when_cell_has_number_format(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Amount"], [["Bolt", 1234567]])
    table.rows[0].cells[1].display = "12,34,567.00"
    assert render_row(table, table.rows[0]) == "Row 2: Item: Bolt | Amount: 12,34,567.00"


def test_render_row_marks_total_row(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Amount"], [["Bolt", 5], ["Nut", 6], ["Total", 11]])
    total = next(r for r in table.rows if r.is_total_row)
    assert (render_row(table, total) or "").startswith("Row 4 [total]: ")


def test_render_row_skips_hidden_cells_unless_asked(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 10]])
    table.rows[0].cells[1].flags.append("hidden")
    assert render_row(table, table.rows[0]) == "Row 2: Item: Bolt"
    assert render_row(table, table.rows[0], include_hidden=True) == "Row 2: Item: Bolt | Qty: 10"


def test_render_row_returns_none_when_every_cell_is_hidden(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 10]])
    for cell in table.rows[0].cells:
        cell.flags.append("hidden")
    assert render_row(table, table.rows[0]) is None


def test_column_line_lists_header_names(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 10]])
    assert column_line(table) == "Columns: Item | Qty"
