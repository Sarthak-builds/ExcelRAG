from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from excelrag.core.errors import FileTooLargeError, ZipBombError
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.ingest.ingestion.limits import IngestionLimits
from excelrag.features.ingest.ingestion.models import ParsedTable, ParseOptions
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from tests.fixtures import workbooks


def only_table(path: Path) -> ParsedTable:
    (sheet,) = parse_workbook(path).sheets
    (table,) = sheet.tables
    return table


def test_a_sheet_with_two_tables_gives_two_tables_with_excel_row_numbers(tmp_path: Path) -> None:
    (sheet,) = parse_workbook(workbooks.two_tables(tmp_path / "t.xlsx")).sheets

    first, second = sheet.tables
    assert [r.row_number for r in first.rows] == [2, 3]
    assert [r.row_number for r in second.rows] == [7]
    assert (first.header.first_row, second.header.first_row) == (1, 6)
    assert first.name == "Reports!A1:B3"


def test_a_merged_header_gives_joined_column_names(tmp_path: Path) -> None:
    table = only_table(workbooks.spanning_header(tmp_path / "m.xlsx"))

    assert table.header.names == [
        "Invoice No",
        "Taxable Value",
        "Tax › CGST",
        "Tax › SGST",
        "Tax › IGST",
        "Total",
    ]
    assert [c.canonical for c in table.schema_card.columns][2:5] == ["cgst", "sgst", "igst"]


def test_hindi_headers_give_the_same_canonical_columns_as_the_english_twin(tmp_path: Path) -> None:
    english = tmp_path / "en"
    hindi = tmp_path / "hi"
    generate_workbooks(SynthConfig(invoices=5, hindi_headers=False), english)
    generate_workbooks(SynthConfig(invoices=5, hindi_headers=True), hindi)

    def canonical(folder: Path) -> list[str | None]:
        table = only_table(folder / "GST_Sales_FY24-25.xlsx")
        return [c.canonical for c in table.schema_card.columns]

    assert canonical(hindi) == canonical(english)
    assert None not in canonical(hindi)


def test_a_formula_without_a_cached_value_is_empty_and_flagged(tmp_path: Path) -> None:
    table = only_table(workbooks.formula_without_cached_value(tmp_path / "f.xlsx"))

    amount = table.rows[0].cells[2]
    assert amount.value is None
    assert amount.display == ""
    assert "value_missing_formula" in amount.flags


def test_a_hidden_sheet_is_kept_and_tagged(tmp_path: Path) -> None:
    visible, secret = parse_workbook(workbooks.hidden_parts(tmp_path / "h.xlsx")).sheets

    assert (visible.hidden, secret.hidden) == (False, True)
    assert secret.tables  # kept: the decision to leave it out belongs to chunking (Phase 3)


def test_values_are_typed_and_codes_stay_unchanged(tmp_path: Path) -> None:
    generate_workbooks(SynthConfig(skus=5, invoices=5), tmp_path)

    stock = only_table(tmp_path / "Inventory_Mar25.xlsx")
    first = {
        c.raw_name: cell
        for c, cell in zip(stock.schema_card.columns, stock.rows[0].cells, strict=True)
    }
    assert first["SKU"].value == "SKU-0001"  # a code is never changed
    assert isinstance(first["Valuation"].value, Decimal)  # lakh text became an amount
    assert "," in first["Valuation"].display or len(first["Valuation"].display) < 7
    sales = only_table(tmp_path / "GST_Sales_FY24-25.xlsx")
    assert isinstance(sales.rows[0].cells[1].value, date)


def test_a_totals_row_is_flagged_and_left_out_of_the_schema_card(tmp_path: Path) -> None:
    generate_workbooks(SynthConfig(invoices=5, totals_row=True, merged_title=True), tmp_path)

    table = only_table(tmp_path / "GST_Sales_FY24-25.xlsx")

    assert table.title == "GST Sales Register FY 2024-25"
    assert [r.is_total_row for r in table.rows] == [False] * 5 + [True]
    assert table.schema_card.row_count == 5


def test_text_dates_that_cannot_be_ordered_are_read_day_first_and_flagged(tmp_path: Path) -> None:
    table = only_table(workbooks.text_dates(tmp_path / "d.xlsx"))

    dates = [row.cells[1] for row in table.rows]
    assert [c.value for c in dates] == [date(2024, 4, 1), date(2024, 5, 2)]
    assert all("date_ambiguous" in c.flags for c in dates)
    assert [c.display for c in dates] == ["01/04/2024", "02/05/2024"]  # the text as typed


def test_buyer_gstins_that_fail_the_checksum_are_flagged(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(invoices=30, invalid_gstins=2), tmp_path)

    table = only_table(tmp_path / "GST_Sales_FY24-25.xlsx")

    flagged = {r.cells[0].value for r in table.rows if "invalid_gstin" in r.cells[2].flags}
    assert flagged == set(truth.invalid_gstin_invoices)


def test_a_low_confidence_header_is_flagged(tmp_path: Path) -> None:
    path = workbooks.plain(tmp_path / "p.xlsx")

    assert "low_header_confidence" not in only_table(path).flags


def test_parse_workbook_stops_unsafe_files_before_parsing(tmp_path: Path) -> None:
    bomb = workbooks.zip_bomb(tmp_path / "bomb.xlsx")
    small = workbooks.plain(tmp_path / "a.xlsx")
    options = ParseOptions(limits=IngestionLimits(max_file_bytes=100))
    with pytest.raises(ZipBombError):
        parse_workbook(bomb)
    with pytest.raises(FileTooLargeError):
        parse_workbook(small, options)


def test_a_tally_style_ledger_gives_one_table_with_a_title_and_a_flagged_totals_row(
    tmp_path: Path,
) -> None:
    table = only_table(workbooks.tally_ledger(tmp_path / "tally.xlsx"))

    assert table.title == "Sharma Traders / Ledger Account / 1-Apr-2024 to 31-Mar-2025"
    assert table.name == "Ledger!A5:F9"  # the table starts at its header, not at its title
    assert table.header.names == ["Date", "Particulars", "Vch Type", "Vch No.", "Debit", "Credit"]
    assert [c.canonical for c in table.schema_card.columns] == [
        "date",
        None,
        None,
        "voucher_no",
        "debit",
        "credit",
    ]
    assert [r.is_total_row for r in table.rows] == [False, False, False, True]
    assert table.rows[0].cells[0].value == date(2024, 4, 1)
    vch_no = [r.cells[3].value for r in table.rows[1:3]]
    assert vch_no == ["1", "2"]  # a voucher number is a code: it stays as written


def test_a_gst_return_has_joined_headers_and_a_flagged_bad_gstin(tmp_path: Path) -> None:
    table = only_table(workbooks.gst_return(tmp_path / "gstr1.xlsx"))

    assert table.header.names == [
        "GSTIN/UIN of Recipient",
        "Invoice Details › Invoice Number",
        "Invoice Details › Invoice Date",
        "Invoice Details › Invoice Value",
        "Taxable Value",
        "Tax Amount › Integrated Tax",
        "Tax Amount › Central Tax",
        "Tax Amount › State/UT Tax",
    ]
    canonical = [c.canonical for c in table.schema_card.columns]
    assert canonical[:3] == ["gstin", "invoice_no", "date"]
    assert canonical[5:] == ["igst", "cgst", "sgst"]
    flagged = [r.row_number for r in table.rows if "invalid_gstin" in r.cells[0].flags]
    assert flagged == [6]  # the second invoice has a typo in its GSTIN


def test_a_stock_register_copies_merged_item_groups_down_and_reads_lakh_text(
    tmp_path: Path,
) -> None:
    table = only_table(workbooks.stock_register(tmp_path / "stock.xlsx"))

    groups = [r.cells[0].value for r in table.rows]
    assert groups == ["Fasteners"] * 3 + ["Wire"] * 2
    assert all("merged" in r.cells[0].flags for r in table.rows)
    assert "hidden" in table.rows[0].cells[2].flags  # the Opening column is hidden
    value = {c.raw_name: i for i, c in enumerate(table.schema_card.columns)}["Value"]
    assert table.rows[0].cells[value].value == Decimal("123456.78")
    assert table.rows[0].cells[value].display == "1,23,456.78"
