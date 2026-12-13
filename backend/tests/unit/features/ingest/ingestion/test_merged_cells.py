from pathlib import Path

from openpyxl import load_workbook

from excelrag.features.ingest.ingestion.merged_cells import expand_merged_cells
from tests.fixtures import workbooks


def test_expand_merged_cells_copies_a_spanning_header_to_every_covered_cell(tmp_path: Path) -> None:
    sheet = load_workbook(workbooks.spanning_header(tmp_path / "a.xlsx")).active
    assert sheet is not None

    cells = expand_merged_cells(sheet)

    assert {(row, col): cell.value for (row, col), cell in cells.items()} == {
        (1, 3): "Tax",
        (1, 4): "Tax",
        (1, 5): "Tax",
    }
    assert cells[(1, 4)].origin == (1, 3)  # the top-left cell holds the real value


def test_expand_merged_cells_copies_a_spanning_row_label_down_the_rows(tmp_path: Path) -> None:
    sheet = load_workbook(workbooks.spanning_row_label(tmp_path / "b.xlsx")).active
    assert sheet is not None

    cells = expand_merged_cells(sheet)

    assert [cells[(row, 1)].value for row in (2, 3, 4)] == ["Sharma Traders"] * 3


def test_expand_merged_cells_covers_a_merged_block_inside_the_data(tmp_path: Path) -> None:
    sheet = load_workbook(workbooks.merged_block_in_data(tmp_path / "c.xlsx")).active
    assert sheet is not None

    cells = expand_merged_cells(sheet)

    assert sorted(cells) == [(3, 3), (3, 4), (4, 3), (4, 4)]
    assert {cell.value for cell in cells.values()} == {7}  # the value of C3, the top-left cell
    assert {cell.range for cell in cells.values()} == {"C3:D4"}


def test_expand_merged_cells_is_empty_when_the_sheet_has_no_merged_ranges() -> None:
    from openpyxl import Workbook

    sheet = Workbook().active
    assert sheet is not None
    sheet["A1"] = "x"

    assert expand_merged_cells(sheet) == {}
