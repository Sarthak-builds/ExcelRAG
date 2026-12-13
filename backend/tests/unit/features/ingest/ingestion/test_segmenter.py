from excelrag.features.ingest.ingestion.segmenter import segment_tables
from excelrag.formats.cell_value import CellValue

BLANK: list[CellValue] = [None, None, None]


def test_two_tables_split_by_blank_rows_get_their_excel_row_numbers() -> None:
    rows: list[list[CellValue]] = [
        ["Invoice No", "Amount", None],  # row 1
        ["INV/1", 100, None],
        ["INV/2", 200, None],
        BLANK,  # row 4
        BLANK,  # row 5
        ["SKU", "Qty", None],  # row 6
        ["S1", 5, None],
    ]

    tables = segment_tables(rows)

    assert [(t.first_row, t.last_row, t.first_col, t.last_col) for t in tables] == [
        (1, 3, 1, 2),
        (6, 7, 1, 2),
    ]


def test_one_blank_row_inside_a_table_does_not_split_it() -> None:
    rows: list[list[CellValue]] = [["A", "B"], [1, 2], [None, None], [3, 4]]

    tables = segment_tables(rows)

    assert [(t.first_row, t.last_row) for t in tables] == [(1, 4)]


def test_tables_side_by_side_split_by_two_blank_columns() -> None:
    rows: list[list[CellValue]] = [
        ["A", "B", None, None, "X", "Y"],
        [1, 2, None, None, 7, 8],
    ]

    tables = segment_tables(rows)

    assert [(t.first_col, t.last_col) for t in tables] == [(1, 2), (5, 6)]


def test_a_single_cell_above_a_table_is_its_table_title() -> None:
    rows: list[list[CellValue]] = [
        ["Sales Register FY 2024-25", None],  # row 1: the title
        ["Invoice No", "Amount"],
        ["INV/1", 100],
        BLANK[:2],
        BLANK[:2],
        ["Stock Register", None],  # a title set apart by blank rows still belongs to what follows
        BLANK[:2],
        BLANK[:2],
        ["SKU", "Qty"],
        ["S1", 5],
    ]

    tables = segment_tables(rows)

    assert [(t.title, t.title_row, t.first_row) for t in tables] == [
        ("Sales Register FY 2024-25", 1, 2),
        ("Stock Register", 6, 9),
    ]


def test_totals_rows_are_flagged_in_english_and_hindi() -> None:
    rows: list[list[CellValue]] = [
        ["Item", "Amount"],
        ["Bolt", 10],
        ["Total Station Ltd", 5],  # a customer name, not a totals row
        ["Grand Total", 15],
        ["कुल", 15],
        ["Total (INR)", 15],
    ]

    (table,) = segment_tables(rows)

    assert table.totals_rows == [4, 5, 6]


def test_notes_below_a_table_are_not_part_of_any_table() -> None:
    rows: list[list[CellValue]] = [
        ["Item", "Amount"],
        ["Bolt", 10],
        [None, None],
        ["* all amounts in INR", None],
    ]

    tables = segment_tables(rows)

    assert [(t.first_row, t.last_row) for t in tables] == [(1, 2)]
