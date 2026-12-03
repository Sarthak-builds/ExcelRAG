from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from excelrag.core.errors import InvalidDateError
from excelrag.ingestion.normalize.dates import (
    excel_serial_to_date,
    fy_period,
    parse_date,
    parse_date_column,
    parse_period,
)


def test_excel_serial_to_date_reads_days_since_1899_12_30() -> None:
    assert excel_serial_to_date(45383) == date(2024, 4, 1)
    assert excel_serial_to_date(45383.75) == date(2024, 4, 1)  # the time of day is ignored


def test_excel_serial_to_date_raises_for_serials_before_the_fake_leap_day() -> None:
    with pytest.raises(InvalidDateError):
        excel_serial_to_date(60)


@pytest.mark.parametrize(
    "text",
    [
        "01/04/2024",
        "01-04-2024",
        "01.04.2024",
        "1/4/2024",
        "1-Apr-24",
        "1 Apr 2024",
        "01-Apr-2024",
        "2024-04-01",
    ],
)
def test_parse_date_reads_indian_formats_day_first(text: str) -> None:
    assert parse_date(text) == date(2024, 4, 1)


def test_parse_date_reads_month_first_when_told() -> None:
    assert parse_date("04/13/2024", day_first=False) == date(2024, 4, 13)


def test_parse_date_two_digit_year_00_to_69_is_2000s_and_70_to_99_is_1900s() -> None:
    assert parse_date("1-Apr-69") == date(2069, 4, 1)
    assert parse_date("1-Apr-70") == date(1970, 4, 1)


@pytest.mark.parametrize("text", ["", "hello", "31/02/2024", "13/13/2024", "1-Foo-24"])
def test_parse_date_raises_typed_error_when_text_is_not_a_date(text: str) -> None:
    with pytest.raises(InvalidDateError):
        parse_date(text)


def test_parse_date_column_is_day_first_when_a_cell_has_a_day_above_12() -> None:
    column = parse_date_column(["13/04/2024", "01/04/2024"])

    assert column.dates == [date(2024, 4, 13), date(2024, 4, 1)]
    assert (column.day_first, column.ambiguous) == (True, False)


def test_parse_date_column_is_month_first_when_a_cell_has_a_month_above_12() -> None:
    column = parse_date_column(["04/13/2024", "04/01/2024"])

    assert column.dates == [date(2024, 4, 13), date(2024, 4, 1)]
    assert (column.day_first, column.ambiguous) == (False, False)


def test_parse_date_column_defaults_to_day_first_and_flags_when_nothing_decides() -> None:
    column = parse_date_column(["01/04/2024", "02/05/2024"])

    assert column.dates == [date(2024, 4, 1), date(2024, 5, 2)]
    assert (column.day_first, column.ambiguous) == (True, True)


def test_parse_date_column_keeps_dates_serials_and_empty_cells() -> None:
    column = parse_date_column([date(2024, 4, 1), 45383, "", None, "1-Apr-24"])

    assert column.dates == [date(2024, 4, 1), date(2024, 4, 1), None, None, date(2024, 4, 1)]
    assert column.ambiguous is False  # nothing numeric-ambiguous in the column


def test_parse_date_column_raises_when_cells_prove_both_orders() -> None:
    with pytest.raises(InvalidDateError):
        parse_date_column(["13/04/2024", "04/13/2024"])


def test_fy_period_starts_1_april() -> None:
    assert fy_period(2024) == (date(2024, 4, 1), date(2025, 3, 31))


@pytest.mark.parametrize("text", ["FY 2024-25", "FY2024-25", "FY 24-25", "fy 2024-2025", "FY25"])
def test_parse_period_reads_financial_year_forms(text: str) -> None:
    assert parse_period(text) == (date(2024, 4, 1), date(2025, 3, 31))


@pytest.mark.parametrize(
    ("text", "start", "end"),
    [
        ("Q1 FY25", date(2024, 4, 1), date(2024, 6, 30)),
        ("Q2 FY25", date(2024, 7, 1), date(2024, 9, 30)),
        ("Q3 FY25", date(2024, 10, 1), date(2024, 12, 31)),
        ("Q4 FY25", date(2025, 1, 1), date(2025, 3, 31)),
        ("Q2 FY 2024-25", date(2024, 7, 1), date(2024, 9, 30)),
    ],
)
def test_parse_period_reads_quarters_of_a_financial_year(text: str, start: date, end: date) -> None:
    assert parse_period(text) == (start, end)


@pytest.mark.parametrize("text", ["", "FY", "FY 2024-26", "Q5 FY25", "2024-25", "Q2"])
def test_parse_period_raises_typed_error_when_text_is_not_a_period(text: str) -> None:
    with pytest.raises(InvalidDateError):
        parse_period(text)


_REAL_DATES = st.dates(min_value=date(1900, 3, 1), max_value=date(2100, 12, 31))


@given(_REAL_DATES)
def test_parse_date_reads_back_a_written_day_first_date(day: date) -> None:
    assert parse_date(day.strftime("%d/%m/%Y")) == day
    assert parse_date(day.strftime("%d-%b-%Y")) == day


@given(_REAL_DATES)
def test_excel_serial_to_date_reads_back_the_serial_of_a_date(day: date) -> None:
    assert excel_serial_to_date((day - date(1899, 12, 30)).days) == day
