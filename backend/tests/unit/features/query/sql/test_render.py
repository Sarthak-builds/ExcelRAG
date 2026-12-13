from datetime import date
from decimal import Decimal

from excelrag.features.query.sql.executor import SqlResult
from excelrag.features.query.sql.render import render_result, render_value


def test_render_value_shows_exact_decimal_and_indian_grouping() -> None:
    assert render_value(Decimal("5135884.880000")) == "5135884.88 (51,35,884.88)"


def test_render_value_drops_trailing_zeros_of_whole_numbers() -> None:
    assert render_value(Decimal("2837.000000")) == "2837 (2,837)"
    assert render_value(Decimal("15.000000")) == "15"


def test_render_value_keeps_more_than_two_decimals() -> None:
    assert render_value(Decimal("8615.855")) == "8615.855 (8,615.855)"


def test_render_value_handles_negative_integers_dates_text_and_null() -> None:
    assert render_value(Decimal("-1234567.5")) == "-1234567.5 (-12,34,567.5)"
    assert render_value(1234567) == "1234567 (12,34,567)"
    assert render_value(date(2024, 6, 3)) == "2024-06-03"
    assert render_value("Pune") == "Pune"
    assert render_value(None) == "NULL"


def test_render_result_lists_sql_tables_rows_and_columns() -> None:
    result = SqlResult(sql="SELECT SUM(x) AS total FROM a", columns=["total"],
                       rows=[[Decimal("10.50")]])  # fmt: skip
    text = render_result(result, {"a": [2, 3, 4, 7]})
    assert "SQL: SELECT SUM(x) AS total FROM a" in text
    assert "a: rows 2-4, 7 (4 rows)" in text
    assert "total\n10.5" in text


def test_render_result_cuts_long_results_and_says_so() -> None:
    result = SqlResult(sql="SELECT n FROM a", columns=["n"], rows=[[n] for n in range(80)])
    text = render_result(result, {}, max_rows=50)
    assert text.count("\n") < 70
    assert "first 50 of 80 rows" in text


def test_render_result_says_when_the_database_cut_the_rows() -> None:
    result = SqlResult(sql="SELECT n FROM a", columns=["n"], rows=[[1]], truncated=True)
    assert "more rows exist" in render_result(result, {})
