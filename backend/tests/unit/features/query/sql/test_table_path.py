from pathlib import Path

from excelrag.features.query.sql.table_path import resolve_table_path

TABLES = Path("/app/data/tables")


def test_windows_absolute_path_resolves_under_tables_dir_when_stored_on_another_machine() -> None:
    stored = r"C:\Workspace\ExcelRAG\data\tables\0f3a\gst_sales__sales.parquet"
    assert resolve_table_path(stored, TABLES) == TABLES / "0f3a" / "gst_sales__sales.parquet"


def test_linux_absolute_path_resolves_under_tables_dir_when_stored_elsewhere() -> None:
    stored = "/home/dev/ExcelRAG/data/tables/0f3a/gst_sales__sales.parquet"
    assert resolve_table_path(stored, TABLES) == TABLES / "0f3a" / "gst_sales__sales.parquet"


def test_relative_path_resolves_under_tables_dir_when_stored_relative() -> None:
    assert resolve_table_path("0f3a/gst_sales__sales.parquet", TABLES) == (
        TABLES / "0f3a" / "gst_sales__sales.parquet"
    )
