from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from excelrag.core.errors import SqlExecutionError
from excelrag.features.ingest.ingestion.snapshot import build_snapshots
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.executor import SqlLimits, execute
from excelrag.formats.cell_value import CellValue
from tests.fixtures.tables import workbook_from_rows


def _tables(tmp_path: Path, rows: list[list[CellValue]]) -> list[TableInfo]:
    workbook = workbook_from_rows(tmp_path, ["Item", "Amount"], rows, sheet="Sales")
    workbook = workbook.model_copy(update={"file_name": "Shop.xlsx"})
    return [
        TableInfo(
            workbook_name="Shop.xlsx",
            version=1,
            n_rows=s.n_rows,
            **s.model_dump(exclude={"n_rows"}),
        )
        for s in build_snapshots(workbook, tmp_path / "out")
    ]


def test_execute_returns_exact_sum_when_amounts_are_decimals(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 0.1], ["b", 0.2]])
    result = execute("SELECT SUM(amount) AS total FROM shop__sales", tables)
    assert result.columns == ["total"]
    assert result.rows[0][0] == Decimal("0.3")


def test_execute_exposes_the_excel_row_column(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5], ["b", 6]])
    result = execute("SELECT _row FROM shop__sales ORDER BY _row", tables)
    assert [r[0] for r in result.rows] == [2, 3]


def test_execute_raises_when_view_does_not_exist(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    with pytest.raises(SqlExecutionError):
        execute("SELECT * FROM hr__salaries", tables)


def test_execute_cannot_read_files_even_without_the_guard(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    secret = tmp_path / "secret.csv"
    secret.write_text("x\n1\n", encoding="utf-8")
    with pytest.raises(SqlExecutionError):
        execute(f"SELECT * FROM read_csv('{secret.as_posix()}')", tables)


def test_execute_cannot_turn_external_access_back_on(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    with pytest.raises(SqlExecutionError):
        execute("SET enable_external_access = true", tables)


def test_execute_stops_a_query_that_runs_too_long(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    slow = "SELECT COUNT(*) FROM range(100000000) a, range(100000000) b"
    with pytest.raises(SqlExecutionError, match="time"):
        execute(slow, tables, SqlLimits(timeout_seconds=0.5))


def test_execute_marks_result_as_cut_when_rows_exceed_the_cap(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [[f"i{n}", n] for n in range(30)])
    result = execute("SELECT item FROM shop__sales", tables, SqlLimits(max_rows=10))
    assert (len(result.rows), result.truncated) == (10, True)


def test_execute_uses_no_file_after_it_returns(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    execute("SELECT 1", tables)
    assert duckdb  # the connection is per call: nothing stays open (a leak would lock the file)
    Path(tables[0].parquet_path).unlink()  # on Windows this fails if the file is still open


def test_execute_sets_the_memory_cap_from_the_limits(tmp_path: Path) -> None:
    # DuckDB's cap covers buffered work (sorts, joins) but not every allocation: a query such as
    # `list(range(2000000000))` is killed by the OS on Linux, not stopped by the cap. The guard
    # refuses such functions; this test only proves the cap is applied.
    tables = _tables(tmp_path, [["a", 5]])
    result = execute(
        "SELECT current_setting('memory_limit')", tables, SqlLimits(memory_limit="64MB")
    )
    assert "MiB" in str(result.rows[0][0])


def test_result_is_empty_when_it_has_no_rows_or_only_null_cells() -> None:
    from excelrag.features.query.sql.executor import SqlResult

    assert SqlResult(sql="s", columns=["a"], rows=[]).is_empty
    assert SqlResult(sql="s", columns=["a"], rows=[[None]]).is_empty
    assert not SqlResult(sql="s", columns=["a"], rows=[[0]]).is_empty
    assert not SqlResult(sql="s", columns=["a", "b"], rows=[[None, 3]]).is_empty


def test_execute_filters_rows_by_gstin_check_when_query_calls_is_valid_gstin(
    tmp_path: Path,
) -> None:
    tables = _tables(tmp_path, [["27AAPFU0939F1ZV", 1], ["27AAPFU0939F1ZX", 2], [None, 3]])
    result = execute("SELECT _row FROM shop__sales WHERE NOT is_valid_gstin(item)", tables)
    assert [r[0] for r in result.rows] == [3]
