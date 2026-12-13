from datetime import datetime
from pathlib import Path

import pytest

from excelrag.core.errors import TooManyCellsError, ZipBombError
from excelrag.features.ingest.ingestion.limits import IngestionLimits
from excelrag.features.ingest.ingestion.reader import read_raw_sheets, read_with_calamine
from tests.fixtures import workbooks

LIMITS = IngestionLimits()


def test_read_raw_sheets_keeps_values_and_number_formats(tmp_path: Path) -> None:
    (sheet,) = read_raw_sheets(workbooks.number_formats(tmp_path / "f.xlsx"), LIMITS)

    amount, day, rate = sheet.rows[1]
    assert (amount.value, amount.number_format) == (1234567.5, "#,##0.00")
    assert (day.value, day.number_format) == (datetime(2024, 4, 1), "dd-mmm-yy")
    assert (rate.value, rate.number_format) == (0.125, "0.00%")
    assert sheet.rows[0][0].value == "Amount"


def test_read_raw_sheets_copies_merged_values_and_flags_the_cells(tmp_path: Path) -> None:
    (sheet,) = read_raw_sheets(workbooks.spanning_header(tmp_path / "m.xlsx"), LIMITS)

    header = sheet.rows[0]
    assert [c.value for c in header[2:5]] == ["Tax", "Tax", "Tax"]
    assert all("merged" in c.flags for c in header[2:5])
    assert "merged" not in header[0].flags
    assert [c.merged_copy for c in header[2:5]] == [False, True, True]  # only C1 holds the value


def test_formula_without_cached_value_is_empty_and_flagged(tmp_path: Path) -> None:
    (sheet,) = read_raw_sheets(workbooks.formula_without_cached_value(tmp_path / "f.xlsx"), LIMITS)

    amount = sheet.rows[1][2]
    assert amount.value is None  # never invent a value
    assert "value_missing_formula" in amount.flags
    assert "has_formula" in amount.flags
    assert sheet.rows[1][0].flags == []


def test_hidden_sheets_rows_and_columns_are_kept_and_tagged(tmp_path: Path) -> None:
    sheets = read_raw_sheets(workbooks.hidden_parts(tmp_path / "h.xlsx"), LIMITS)

    visible, secret = sheets
    assert (visible.name, visible.hidden) == ("Visible", False)
    assert (secret.name, secret.hidden, secret.rows[0][0].value) == ("Secret", True, "scratch")
    assert visible.rows[2][0].value == 4  # the hidden row is still read
    assert "hidden" in visible.rows[2][0].flags
    assert "hidden" in visible.rows[1][2].flags  # the hidden column C
    assert "hidden" not in visible.rows[1][0].flags


def test_read_raw_sheets_reads_a_semicolon_csv_as_one_sheet(tmp_path: Path) -> None:
    (sheet,) = read_raw_sheets(workbooks.semicolon_csv(tmp_path / "items.csv"), LIMITS)

    assert sheet.name == "items"
    assert [[c.value for c in row] for row in sheet.rows] == [
        ["Item", "Qty"],
        ["Bolt", "10"],
        ["Nut", "20"],
    ]


def test_read_with_calamine_gives_values_and_sheet_visibility(tmp_path: Path) -> None:
    # calamine also reads .xlsx, so this proves the mapping. We have no .xls file to test with.
    visible, secret = read_with_calamine(workbooks.hidden_parts(tmp_path / "h.xlsx"))

    assert (visible.name, visible.hidden, secret.hidden) == ("Visible", False, True)
    assert [c.value for c in visible.rows[1]] == [1, 2, 3]
    assert visible.rows[1][0].number_format == "General"  # calamine does not give formats


def test_read_raw_sheets_raises_when_a_sheet_has_too_many_cells(tmp_path: Path) -> None:
    path = workbooks.plain(tmp_path / "p.xlsx", rows=10)

    with pytest.raises(TooManyCellsError):
        read_raw_sheets(path, IngestionLimits(max_cells_per_sheet=5))


def test_read_raw_sheets_checks_the_file_first(tmp_path: Path) -> None:
    with pytest.raises(ZipBombError):
        read_raw_sheets(workbooks.zip_bomb(tmp_path / "bomb.xlsx"), LIMITS)
