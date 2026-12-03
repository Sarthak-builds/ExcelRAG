from datetime import date, datetime

import pytest

from excelrag.ingestion.normalize.display import display_value


@pytest.mark.parametrize(
    ("value", "fmt", "expected"),
    [
        (10, "General", "10"),
        (10.5, "General", "10.5"),
        (0.1 + 0.2, "General", "0.3"),
        (1234.5, "0.00", "1234.50"),
        (2.5, "0", "3"),  # Excel rounds half away from zero
        (0.5, "0%", "50%"),
        (0.125, "0.00%", "12.50%"),
        (123456.789, "#,##0.00", "1,23,456.79"),
        (1234567, "#,##0", "12,34,567"),
        (999, "#,##0", "999"),
        (1234567, r"[>=10000000]##\,##\,##\,##0;[>=100000]##\,##\,##0;##,##0", "12,34,567"),
        (1234.5, '"₹"#,##0.00', "₹1,234.50"),
        (1234.5, "[$₹-4009] #,##0.00", "₹ 1,234.50"),
        (-1234.5, "#,##0.00;(#,##0.00)", "(1,234.50)"),
        (-1234.5, "#,##0.00_);[Red](#,##0.00)", "(1,234.50)"),
        (-5, "0", "-5"),
    ],
)
def test_display_value_formats_numbers_as_excel_shows_them(
    value: float, fmt: str, expected: str
) -> None:
    result = display_value(value, fmt)

    assert result.text == expected
    assert result.approximated is False


@pytest.mark.parametrize(
    ("fmt", "expected"),
    [
        ("dd/mm/yyyy", "01/04/2024"),
        ("dd-mm-yyyy", "01-04-2024"),
        ("dd.mm.yyyy", "01.04.2024"),
        ("d-mmm-yy", "1-Apr-24"),
        ("dd-mmm-yyyy", "01-Apr-2024"),
        ("yyyy-mm-dd", "2024-04-01"),
        ("mmmm d, yyyy", "April 1, 2024"),
    ],
)
def test_display_value_formats_dates_as_excel_shows_them(fmt: str, expected: str) -> None:
    assert display_value(date(2024, 4, 1), fmt).text == expected
    assert display_value(datetime(2024, 4, 1, 9, 30), fmt).text == expected


def test_display_value_keeps_text_booleans_and_empty_cells() -> None:
    assert display_value("INV/24-25/0412", "General").text == "INV/24-25/0412"
    assert display_value("1,00,000", "0.00").text == "1,00,000"  # text stays as typed
    assert display_value(True, "General").text == "TRUE"
    assert display_value(None, "General").text == ""


@pytest.mark.parametrize(
    ("value", "fmt"),
    [(1234, "0.0E+00"), (0.5, "# ?/?"), (1234567890, "000-000-0000")],
)
def test_display_value_falls_back_to_str_and_flags_a_format_it_does_not_know(
    value: float, fmt: str
) -> None:
    result = display_value(value, fmt)

    assert result.text == str(value)
    assert result.approximated is True


def test_display_value_flags_a_time_format_as_approximated() -> None:
    moment = datetime(2024, 4, 1, 9, 30)

    result = display_value(moment, "h:mm AM/PM")

    assert result.text == str(moment)
    assert result.approximated is True


def test_display_value_prints_escaped_and_quoted_text_from_the_format() -> None:
    assert display_value(5, r"0\ \u\n\i\t").text == "5 unit"
    assert display_value(1234.5, '0.00" Cr"').text == "1234.50 Cr"
    assert display_value(date(2024, 4, 1), r"dd\-mm\-yyyy").text == "01-04-2024"
