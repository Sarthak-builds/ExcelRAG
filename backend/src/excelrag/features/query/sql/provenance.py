from collections.abc import Sequence

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from excelrag.core.errors import SqlExecutionError, SqlRejectedError
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.executor import SqlLimits, execute
from excelrag.features.query.sql.guard import GuardedSql, guard

ROW_CAP = 100  # Excel rows listed per table (spec 06, decision 12)


def _single_table_select(sql: str) -> exp.Select | None:
    try:
        root = sqlglot.parse_one(sql, read="duckdb")
    except SqlglotError:
        return None
    if not isinstance(root, exp.Select) or root.args.get("joins") or root.args.get("with_"):
        return None
    if len(list(root.find_all(exp.Select))) != 1:  # a subquery: not simple enough to rewrite
        return None
    source = root.args.get("from_") or root.args.get("from")
    if source is None or not isinstance(source.this, exp.Table):
        return None
    return root


def source_rows(
    sql: str,
    tables: Sequence[TableInfo],
    limits: SqlLimits | None = None,
    cap: int = ROW_CAP,
) -> dict[str, list[int]]:
    """The Excel rows a simple query reads, for the citation `[SQL]`: the same FROM and WHERE,
    but selecting `_row`. Joins and subqueries give no list (an aggregate over them has no
    single row set to point at). Never raises: the citation is a help, not the answer."""
    root = _single_table_select(sql)
    if root is None:
        return {}
    source = root.args.get("from_") or root.args.get("from")
    if source is None:
        return {}
    view = source.this.name
    where = root.args.get("where")
    query = exp.select("_row").from_(view)
    if where is not None:
        query = query.where(where.this.copy())
    try:
        guarded: GuardedSql = guard(
            query.order_by("_row").limit(cap).sql(dialect="duckdb"),
            {t.view_name for t in tables},
            cap,
        )
        result = execute(guarded.sql, tables, limits)
    except (SqlExecutionError, SqlRejectedError):
        return {}
    return {view: [int(str(row[0])) for row in result.rows]}
