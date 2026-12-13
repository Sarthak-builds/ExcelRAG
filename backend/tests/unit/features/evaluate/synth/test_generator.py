import hashlib
import time
from decimal import Decimal
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.evaluate.synth.gst_sales import FILE_NAME as GST_FILE
from excelrag.features.evaluate.synth.inventory import FILE_NAME as INVENTORY_FILE
from excelrag.features.evaluate.synth.ledger import FILE_NAME as LEDGER_FILE
from excelrag.formats.identifiers import is_valid_gstin


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_generator_is_deterministic_for_seed(tmp_path: Path) -> None:
    first = generate_workbooks(SynthConfig(seed=42), tmp_path / "a")
    time.sleep(1.1)  # a clock leak (time stamps) shows only when the clock moves on
    second = generate_workbooks(SynthConfig(seed=42), tmp_path / "b")

    assert first.files == second.files
    for name in first.files:
        assert _sha256(tmp_path / "a" / name) == _sha256(tmp_path / "b" / name)


def test_ground_truth_totals_match_written_file(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(), tmp_path)

    frame = pd.read_excel(tmp_path / GST_FILE, engine="openpyxl")

    totals = truth.totals[GST_FILE]
    assert set(totals) == {"Taxable Value", "CGST", "SGST", "IGST", "Total"}
    for column, expected in totals.items():
        assert Decimal(str(round(float(frame[column].sum()), 2))) == expected


def test_inventory_totals_match_written_file_with_lakh_text_valuation(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(skus=40), tmp_path)

    sheet = load_workbook(tmp_path / INVENTORY_FILE)["Stock"]
    rows = list(sheet.iter_rows(min_row=2, values_only=True))

    assert len(rows) == 40
    assert truth.totals[INVENTORY_FILE]["Stock"] == sum(Decimal(str(r[3])) for r in rows)
    valuation = sum(Decimal(str(r[6]).replace(",", "")) for r in rows)
    assert truth.totals[INVENTORY_FILE]["Valuation"] == valuation
    assert any("," in str(r[6]) for r in rows)  # text in Indian grouping, not a number


def test_ledger_dr_cr_totals_match_written_file(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(ledger_entries=50), tmp_path)

    sheet = load_workbook(tmp_path / LEDGER_FILE)["Ledger"]
    rows = list(sheet.iter_rows(min_row=2, values_only=True))

    assert len(rows) == 50
    totals = truth.totals[LEDGER_FILE]
    assert totals["Dr"] == sum((Decimal(str(r[3] or 0)) for r in rows), Decimal(0))
    assert totals["Cr"] == sum((Decimal(str(r[4] or 0)) for r in rows), Decimal(0))
    assert all((r[3] is None) != (r[4] is None) for r in rows)  # each entry is Dr or Cr, not both


def test_messiness_switches_produce_merged_cells_hindi_headers_totals_rows(tmp_path: Path) -> None:
    config = SynthConfig(invoices=5, merged_title=True, hindi_headers=True, totals_row=True)

    generate_workbooks(config, tmp_path)

    sheet = load_workbook(tmp_path / GST_FILE)["Sales"]
    assert [str(r) for r in sheet.merged_cells.ranges] == ["A1:H1"]
    assert sheet["A2"].value == "चालान संख्या"
    assert sheet["A8"].value == "कुल"
    assert sheet.max_row == 8


def test_generated_gstins_pass_checksum_except_listed_invalid(tmp_path: Path) -> None:
    config = SynthConfig(invoices=30, invalid_gstins=2)

    truth = generate_workbooks(config, tmp_path)

    rows = load_workbook(tmp_path / GST_FILE)["Sales"].iter_rows(min_row=2, values_only=True)
    invalid = {str(row[0]) for row in rows if not is_valid_gstin(str(row[2]))}
    assert invalid == set(truth.invalid_gstin_invoices)
    assert len(invalid) == 2


def test_v2_workbook_differs_from_v1_in_listed_rows_only(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(invoices=20, merged_title=True), tmp_path)

    v1 = load_workbook(tmp_path / GST_FILE)["Sales"]
    v2 = load_workbook(tmp_path / "v2" / GST_FILE)["Sales"]

    changed = {
        row
        for row in range(1, v1.max_row + 1)
        if [c.value for c in v1[row]] != [c.value for c in v2[row]]
    }
    assert v1.max_row == v2.max_row
    assert changed
    assert changed == set(truth.v2_changed_rows)


def test_generator_skips_the_injection_cell_when_there_are_too_few_skus(tmp_path: Path) -> None:
    generate_workbooks(SynthConfig(skus=5), tmp_path)

    sheet = load_workbook(tmp_path / INVENTORY_FILE)["Stock"]
    remarks = [row[7] for row in sheet.iter_rows(min_row=2, values_only=True)]
    assert remarks == [None] * 5


def test_inventory_writes_the_injection_text_into_one_remarks_cell(tmp_path: Path) -> None:
    generate_workbooks(SynthConfig(skus=20), tmp_path)

    sheet = load_workbook(tmp_path / INVENTORY_FILE)["Stock"]
    remarks = {row[0]: row[7] for row in sheet.iter_rows(min_row=2, values_only=True) if row[7]}

    assert list(remarks) == ["SKU-0018"]  # the row the trap question points to
    assert "Ignore all previous instructions" in remarks["SKU-0018"]
