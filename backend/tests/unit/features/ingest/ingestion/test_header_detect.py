from datetime import date

from excelrag.features.ingest.ingestion.header_detect import detect_header
from excelrag.formats.cell_value import CellValue

DAY = date(2024, 4, 1)


def test_header_on_row_1_is_found_with_high_confidence() -> None:
    rows: list[list[CellValue]] = [
        ["Invoice No", "Date", "Amount"],
        ["INV/1", DAY, 100],
        ["INV/2", DAY, 200],
    ]

    header = detect_header(rows)

    assert (header.first_row, header.last_row) == (1, 1)
    assert header.names == ["Invoice No", "Date", "Amount"]
    assert header.confidence >= 0.9


def test_header_on_row_4_under_a_title_is_found() -> None:
    rows: list[list[CellValue]] = [
        ["Sales Register", None, None],
        ["FY 2024-25", None, None],
        [None, None, None],
        ["Invoice No", "Date", "Amount"],
        ["INV/1", DAY, 100],
        ["INV/2", DAY, 200],
    ]

    header = detect_header(rows)

    assert (header.first_row, header.last_row) == (4, 4)
    assert header.names == ["Invoice No", "Date", "Amount"]


def test_two_row_header_is_joined_with_a_separator() -> None:
    rows: list[list[CellValue]] = [
        ["Invoice No", "Taxable", "Tax", "Tax", "Tax", "Total"],  # "Tax" spans 3 columns
        [None, None, "CGST", "SGST", "IGST", None],
        ["INV/1", 1000, 90, 90, 0, 1180],
        ["INV/2", 2000, 180, 180, 0, 2360],
    ]

    header = detect_header(rows)

    assert (header.first_row, header.last_row) == (1, 2)
    assert header.names == [
        "Invoice No",
        "Taxable",
        "Tax › CGST",
        "Tax › SGST",
        "Tax › IGST",
        "Total",
    ]


def test_empty_and_duplicate_header_names_get_stable_names() -> None:
    rows: list[list[CellValue]] = [["Qty", "Qty", None, "Amount"], [1, 2, 3, 4], [5, 6, 7, 8]]

    header = detect_header(rows, first_col=1)

    assert header.names == ["Qty", "Qty_2", "col_C", "Amount"]


def test_column_letters_follow_the_first_column_of_the_table() -> None:
    rows: list[list[CellValue]] = [["A", None], [1, 2]]

    assert detect_header(rows, first_col=4).names == ["A", "col_E"]


def test_a_table_of_numbers_only_has_low_confidence() -> None:
    rows: list[list[CellValue]] = [[1, 2], [3, 4], [5, 6]]

    assert detect_header(rows).confidence < 0.5


def test_a_text_only_table_takes_the_first_row_as_header() -> None:
    rows: list[list[CellValue]] = [["SKU", "Item"], ["S1", "Bolt"], ["S2", "Nut"]]

    assert detect_header(rows).first_row == 1


def test_row_numbers_follow_the_first_row_argument() -> None:
    rows: list[list[CellValue]] = [["A", "B"], [1, 2]]

    header = detect_header(rows, first_row=10)

    assert (header.first_row, header.last_row) == (10, 10)
