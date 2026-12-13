import threading
from collections.abc import Sequence

import duckdb
from pydantic import BaseModel

from excelrag.core.errors import SqlExecutionError
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.functions import register


class SqlLimits(BaseModel):
    timeout_seconds: float = 5.0
    memory_limit: str = "512MB"
    max_rows: int = 1000


class SqlResult(BaseModel):
    sql: str
    columns: list[str]
    rows: list[list[object]]  # Decimal, date, str, int ...: typed, not text
    truncated: bool = False  # more rows existed than `max_rows`
    views: list[str] = []  # the views the query read (set by the caller)

    @property
    def is_empty(self) -> bool:
        """No rows, or only NULL cells: SUM or AVG over no rows. It is "no data", not an answer.
        A COUNT of 0 is not empty: zero is a real value."""
        return all(cell is None for row in self.rows for cell in row)


def _open(tables: Sequence[TableInfo], limits: SqlLimits) -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect(":memory:", config={"memory_limit": limits.memory_limit})
    for table in tables:
        # Data is loaded now, while file access is on. After this nothing can read a file.
        path = table.parquet_path.replace("'", "''")
        # The view name is a slug we made and the path is escaped: no model text gets here.
        statement = (
            f'CREATE TABLE "{table.view_name}" AS SELECT * FROM read_parquet(' + "'" + path + "')"
        )
        connection.execute(statement)
    register(connection)
    connection.execute("SET enable_external_access = false")
    connection.execute("SET lock_configuration = true")
    return connection


def execute(sql: str, tables: Sequence[TableInfo], limits: SqlLimits | None = None) -> SqlResult:
    """Run checked SQL on a fresh in-memory DuckDB that holds only `tables` (one per call).

    The guard is the first defence; this is the second: no external access, a locked
    configuration, a memory cap, a time limit.
    """
    limits = limits or SqlLimits()
    try:
        connection = _open(tables, limits)
    except duckdb.Error as error:
        raise SqlExecutionError(f"could not open the tables: {error}") from error
    timed_out = threading.Event()

    def stop() -> None:
        timed_out.set()
        connection.interrupt()

    timer = threading.Timer(limits.timeout_seconds, stop)
    timer.start()
    try:
        cursor = connection.execute(sql)
        columns = [d[0] for d in cursor.description or []]
        fetched = cursor.fetchmany(limits.max_rows + 1)
    except duckdb.Error as error:
        reason = "time limit reached" if timed_out.is_set() else str(error)
        raise SqlExecutionError(reason) from error
    finally:
        timer.cancel()
        connection.close()
    return SqlResult(
        sql=sql,
        columns=columns,
        rows=[list(row) for row in fetched[: limits.max_rows]],
        truncated=len(fetched) > limits.max_rows,
    )
