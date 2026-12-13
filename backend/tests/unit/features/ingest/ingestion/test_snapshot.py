from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb

from excelrag.features.ingest.ingestion.snapshot import build_snapshots, slug
from tests.fixtures.tables import workbook_from_rows


def _rows(snapshot_path: str) -> list[tuple[object, ...]]:
    return duckdb.connect().execute(f"SELECT * FROM read_parquet('{snapshot_path}')").fetchall()


def test_slug_makes_a_safe_lowercase_word() -> None:
    assert slug("GST_Sales_FY24-25") == "gst_sales_fy24_25"
    assert slug("Tax › CGST") == "tax_cgst"
    assert slug("कुल राशि") == ""  # nothing safe is left: the caller names it col_N


def test_snapshot_names_view_from_workbook_and_sheet(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 5]], sheet="Stock")
    workbook = workbook.model_copy(update={"file_name": "Inventory_Mar25.xlsx"})
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    assert snapshot.view_name == "inventory_mar25__stock"
    assert Path(snapshot.parquet_path).exists()


def test_snapshot_uses_canonical_column_names_and_keeps_raw_header(tmp_path: Path) -> None:
    workbook = workbook_from_rows(
        tmp_path, ["Invoice No", "Taxable Value", "Notes x"], [["INV/1", 100, "a"]]
    )
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    assert [c.name for c in snapshot.columns] == ["invoice_no", "taxable_value", "notes_x"]
    assert snapshot.columns[1].raw == "Taxable Value"


def test_snapshot_names_unmappable_header_col_n_and_makes_names_unique(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["नया नाम", "Zone", "Zone "], [["x", 1, 2]])
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    names = [c.name for c in snapshot.columns]
    assert len(set(names)) == 3
    assert "zone" in names
    assert "zone_2" in names
    assert any(n.startswith("col_") for n in names)


def test_snapshot_stores_exact_decimals_and_the_excel_row(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Amount"], [["a", 0.1], ["b", 0.2]])
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    rows = _rows(snapshot.parquet_path)
    total = sum(r[1] for r in rows)  # type: ignore[misc]
    assert total == Decimal("0.3")  # a float sum would give 0.30000000000000004
    assert [r[-1] for r in rows] == [2, 3]  # `_row` is the last column


def test_snapshot_leaves_out_totals_rows(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Amount"], [["a", 5], ["b", 6], ["Total", 11]])
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    assert snapshot.n_rows == 2


def test_snapshot_types_dates_as_dates(tmp_path: Path) -> None:
    workbook = workbook_from_rows(
        tmp_path, ["Date", "Amount"], [[date(2024, 6, 3), 5], [date(2024, 6, 4), 6]]
    )
    (snapshot,) = build_snapshots(workbook, tmp_path / "out")
    assert _rows(snapshot.parquet_path)[0][0] == date(2024, 6, 3)


def test_snapshot_skips_hidden_sheets_unless_asked(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Qty"], [["a", 1]])
    workbook.sheets[0].hidden = True
    assert build_snapshots(workbook, tmp_path / "out") == []
    assert len(build_snapshots(workbook, tmp_path / "out", include_hidden=True)) == 1
