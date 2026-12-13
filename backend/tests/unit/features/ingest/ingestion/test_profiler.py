from datetime import date, datetime

from excelrag.features.ingest.ingestion.profiler import find_join_hints, profile_table
from excelrag.formats.cell_value import CellValue

Table = tuple[list[str], list[list[CellValue]]]
NAMES = ["Invoice No", "Date", "Warehouse", "Qty", "Valuation", "Flag", "Note"]
ROWS: list[list[CellValue]] = [
    ["INV/1", date(2024, 4, 1), "Indore", 10, "1,23,456.78", True, None],
    ["INV/2", date(2024, 4, 9), "Pune", 20, "2,00,000.00", False, None],
    ["INV/3", date(2024, 4, 5), "Indore", 30, "10.50", True, "late"],
    ["INV/4", date(2024, 4, 7), "Indore", 40, "99", False, None],
]


def test_profile_table_infers_types_and_reads_lakh_text_as_numbers() -> None:
    card = profile_table("Sales!A1:G5", NAMES, ROWS)

    dtypes = {c.raw_name: c.dtype for c in card.columns}
    assert dtypes == {
        "Invoice No": "text",
        "Date": "date",
        "Warehouse": "text",
        "Qty": "number",
        "Valuation": "number",
        "Flag": "bool",
        "Note": "text",
    }
    assert card.row_count == 4


def test_profile_table_gives_null_percent_range_and_canonical_name() -> None:
    card = profile_table("Sales!A1:G5", NAMES, ROWS)
    columns = {c.raw_name: c for c in card.columns}

    assert columns["Note"].null_pct == 75.0
    assert columns["Qty"].null_pct == 0.0
    assert (columns["Qty"].min, columns["Qty"].max) == ("10", "40")
    assert (columns["Valuation"].min, columns["Valuation"].max) == ("10.50", "200000.00")
    assert (columns["Date"].min, columns["Date"].max) == ("2024-04-01", "2024-04-09")
    assert (columns["Invoice No"].canonical, columns["Invoice No"].lang) == ("invoice_no", "en")
    assert columns["Note"].canonical is None  # "note" is not in the lexicon: the raw name stays


def test_profile_table_lists_top_values_for_low_cardinality_columns_only() -> None:
    card = profile_table("Sales!A1:G5", NAMES, ROWS)
    columns = {c.raw_name: c for c in card.columns}

    assert [(v.value, v.count) for v in columns["Warehouse"].top_values] == [
        ("Indore", 3),
        ("Pune", 1),
    ]
    many: list[list[CellValue]] = [[f"code-{i}"] for i in range(30)]
    assert profile_table("t", ["Code"], many).columns[0].top_values == []


def test_profile_table_gives_examples_and_candidate_keys() -> None:
    card = profile_table("Sales!A1:G5", NAMES, ROWS)
    columns = {c.raw_name: c for c in card.columns}

    assert columns["Invoice No"].examples == ["INV/1", "INV/2", "INV/3"]
    assert card.candidate_keys == ["Invoice No", "Date", "Qty", "Valuation"]


def test_profile_table_keeps_a_leading_zero_code_as_text() -> None:
    card = profile_table("t", ["HSN"], [["0402"], ["0403"]])

    assert card.columns[0].dtype == "text"


def test_join_hint_is_found_when_a_canonical_column_has_the_same_values_in_two_tables() -> None:
    sales: Table = (["Invoice No", "Amount"], [["INV/1", 100], ["INV/2", 200], ["INV/3", 300]])
    returns: Table = (["Bill Number", "Reason"], [["INV/2", "damaged"], ["INV/3", "late"]])

    hints = find_join_hints({"Sales": sales, "Returns": returns})

    assert [(h.left, h.right, h.canonical, h.overlap) for h in hints] == [
        ("Sales", "Returns", "invoice_no", 1.0)
    ]


def test_no_join_hint_when_values_barely_overlap_or_columns_differ() -> None:
    sales: Table = (["Invoice No", "Amount"], [["INV/1", 100], ["INV/2", 200], ["INV/3", 300]])
    other: Table = (["Invoice No", "Reason"], [["INV/9", "x"], ["INV/8", "y"], ["INV/1", "z"]])
    stock: Table = (["SKU", "Qty"], [["INV/1", 1], ["INV/2", 2]])

    assert find_join_hints({"Sales": sales, "Other": other, "Stock": stock}) == []


def test_profile_table_shows_a_datetime_as_a_plain_date() -> None:
    card = profile_table("t", ["Day"], [[datetime(2024, 4, 1, 0, 0)], [datetime(2024, 4, 9, 0, 0)]])

    column = card.columns[0]
    assert column.examples == ["2024-04-01", "2024-04-09"]
    assert (column.min, column.max) == ("2024-04-01", "2024-04-09")
    assert [(v.value, v.count) for v in column.top_values] == [("2024-04-01", 1), ("2024-04-09", 1)]


def test_profile_table_reads_dates_written_as_text_as_dates() -> None:
    card = profile_table("t", ["Date"], [["05/04/2024"], ["1-Apr-24"], ["2024-04-09"]])

    column = card.columns[0]
    assert column.dtype == "date"
    assert (column.min, column.max) == ("2024-04-01", "2024-04-09")


def test_profile_table_keeps_code_columns_as_text_even_when_they_look_like_numbers() -> None:
    card = profile_table(
        "t", ["Vch No.", "Invoice No", "Qty"], [["1", "2024", 5], ["2", "2025", 6]]
    )

    assert [c.dtype for c in card.columns] == ["text", "text", "number"]
