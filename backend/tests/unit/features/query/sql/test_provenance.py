from pathlib import Path

from excelrag.features.query.sql.executor import SqlLimits
from excelrag.features.query.sql.provenance import source_rows
from tests.unit.features.query.sql.test_executor import _tables


def test_source_rows_lists_the_excel_rows_the_where_clause_selects(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5], ["b", 50], ["c", 60]])
    rows = source_rows("SELECT SUM(amount) FROM shop__sales WHERE amount > 10", tables)
    assert rows == {"shop__sales": [3, 4]}


def test_source_rows_lists_every_row_when_there_is_no_where(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5], ["b", 6]])
    assert source_rows("SELECT COUNT(*) FROM shop__sales", tables) == {"shop__sales": [2, 3]}


def test_source_rows_is_capped(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [[f"i{n}", n] for n in range(30)])
    rows = source_rows("SELECT COUNT(*) FROM shop__sales", tables, cap=5)
    assert len(rows["shop__sales"]) == 5


def test_source_rows_is_empty_when_the_query_joins_or_uses_a_subquery(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    join = "SELECT 1 FROM shop__sales a JOIN shop__sales b ON a.item = b.item"
    assert source_rows(join, tables) == {}
    assert source_rows("SELECT * FROM (SELECT * FROM shop__sales)", tables) == {}


def test_source_rows_is_empty_when_the_provenance_query_fails(tmp_path: Path) -> None:
    tables = _tables(tmp_path, [["a", 5]])
    assert source_rows("SELECT 1 FROM missing_view", tables, limits=SqlLimits()) == {}
