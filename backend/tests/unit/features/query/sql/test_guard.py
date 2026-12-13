import contextlib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from excelrag.core.errors import SqlRejectedError
from excelrag.features.query.sql.guard import guard

VIEWS = {"gst_sales__sales", "inventory__stock"}


def test_guard_accepts_a_plain_aggregate_on_an_allowed_view() -> None:
    sql = guard("SELECT SUM(taxable_value) FROM gst_sales__sales WHERE cgst > 0", VIEWS).sql
    assert "SUM(taxable_value)" in sql


def test_guard_accepts_group_by_cte_and_join_on_allowed_views() -> None:
    guard(
        "SELECT warehouse, SUM(stock) FROM inventory__stock GROUP BY warehouse ORDER BY 2 DESC",
        VIEWS,
    )
    guard("WITH t AS (SELECT * FROM inventory__stock) SELECT COUNT(*) FROM t", VIEWS)
    guard("SELECT a.item FROM inventory__stock a JOIN gst_sales__sales b ON a.item = b.item", VIEWS)


@pytest.mark.parametrize(
    "attack",
    [
        "DROP TABLE gst_sales__sales",
        "DELETE FROM gst_sales__sales",
        "INSERT INTO gst_sales__sales VALUES (1)",
        "UPDATE gst_sales__sales SET cgst = 0",
        "CREATE TABLE x AS SELECT 1",
        "ATTACH 'other.db'",
        "INSTALL httpfs",
        "LOAD httpfs",
        "COPY gst_sales__sales TO 'out.csv'",
        "PRAGMA database_list",
        "SET enable_external_access = true",
        "SELECT 1; SELECT 2",
        "SELECT 1; DROP TABLE gst_sales__sales",
        "SELECT * FROM read_csv('/etc/passwd')",
        "SELECT * FROM read_parquet('data/tables/x.parquet')",
        "SELECT * FROM 'data/tables/x.parquet'",
        "SELECT * FROM glob('*')",
        "SELECT * FROM salaries__sheet",
        "SELECT * FROM gst_sales__sales, hr__salaries",
        "SELECT * FROM (SELECT * FROM hr__salaries)",
        "SELECT (SELECT COUNT(*) FROM hr__salaries)",
        "SELECT * FROM duckdb_tables()",
        "SELECT * FROM information_schema.tables",
        "SELECT current_setting('home_directory')",
        "EXPLAIN SELECT 1",
        "",
        "not sql at all",
    ],
)
def test_guard_rejects_when_statement_is_not_a_safe_select(attack: str) -> None:
    with pytest.raises(SqlRejectedError):
        guard(attack, VIEWS)


def test_guard_adds_limit_when_the_query_has_none() -> None:
    assert "LIMIT 1000" in guard("SELECT * FROM inventory__stock", VIEWS).sql


def test_guard_lowers_a_larger_limit_to_the_cap() -> None:
    assert "LIMIT 1000" in guard("SELECT * FROM inventory__stock LIMIT 5000000", VIEWS).sql


def test_guard_keeps_a_smaller_limit() -> None:
    assert "LIMIT 5" in guard("SELECT * FROM inventory__stock LIMIT 5", VIEWS).sql


def test_guard_hides_nothing_in_comments() -> None:
    guarded = guard("SELECT 1 FROM inventory__stock -- ; DROP TABLE x", VIEWS)
    assert "DROP" not in guarded.sql  # the executed text is rebuilt from the parsed tree


def test_guard_reports_the_views_the_query_reads() -> None:
    assert guard("SELECT COUNT(*) FROM inventory__stock", VIEWS).views == ["inventory__stock"]


@given(st.text(max_size=200))
def test_guard_only_raises_its_own_error_for_any_text(text: str) -> None:
    with contextlib.suppress(SqlRejectedError):
        guard(text, VIEWS)


@pytest.mark.parametrize(
    "attack",
    [
        "SELECT * FROM inventory__stock LIMIT 100 PERCENT",
        "SELECT * FROM inventory__stock LIMIT 5 BY warehouse",
        "SELECT * FROM UNNEST(range(100000000000))",
        "SELECT repeat('a', 1000000000)",
        "WITH RECURSIVE r AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM r) SELECT * FROM r",
        "SELECT * FROM generate_series(1, 100000000000)",
    ],
)
def test_guard_rejects_when_statement_can_make_huge_data_or_skip_the_limit(attack: str) -> None:
    with pytest.raises(SqlRejectedError):
        guard(attack, VIEWS)


@pytest.mark.parametrize(
    "call",
    [
        "is_valid_gstin(buyer_gstin)",
        "IS_VALID_GSTIN(buyer_gstin)",
        '"is_valid_gstin"(buyer_gstin)',
        "main.is_valid_gstin(buyer_gstin)",
    ],
)
def test_guard_accepts_the_gstin_check_function_when_the_name_has_any_case_or_quote(
    call: str,
) -> None:
    guard(f"SELECT _row FROM gst_sales__sales WHERE NOT {call}", VIEWS)


@pytest.mark.parametrize("name", ["is_valid_gstin_2", "my_udf", "main.read_csv"])
def test_guard_rejects_an_unknown_function_when_the_gstin_function_is_allowed(name: str) -> None:
    with pytest.raises(SqlRejectedError):
        guard(f"SELECT {name}(buyer_gstin) FROM gst_sales__sales", VIEWS)


@pytest.mark.parametrize("args", ["", "buyer_gstin, buyer_gstin"])
def test_guard_rejects_the_gstin_check_function_when_it_has_not_exactly_one_argument(
    args: str,
) -> None:
    with pytest.raises(SqlRejectedError):
        guard(f"SELECT is_valid_gstin({args}) FROM gst_sales__sales", VIEWS)
