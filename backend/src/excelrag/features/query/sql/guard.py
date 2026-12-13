import sqlglot
from pydantic import BaseModel
from sqlglot import exp
from sqlglot.errors import SqlglotError

from excelrag.core.errors import SqlRejectedError
from excelrag.features.query.sql.functions import ALLOWED_FUNCTIONS

# The guard (ADR-0002, architecture §8.2): model-written SQL is parsed, checked, and rebuilt from
# the tree before it runs. We run the rebuilt text, so nothing hides in a comment or a trailing
# statement. Only SELECT on the views we name is allowed.
ROW_CAP = 1000
_DIALECT = "duckdb"


class GuardedSql(BaseModel):
    sql: str  # rebuilt from the parsed tree, with a LIMIT
    views: list[str]  # the views the query reads


def _parse(sql: str) -> exp.Expression:
    try:
        statements = [s for s in sqlglot.parse(sql, read=_DIALECT) if s is not None]
    except SqlglotError as error:
        raise SqlRejectedError(f"not valid SQL: {error}") from error
    if len(statements) != 1:
        raise SqlRejectedError("exactly one statement is allowed")
    root = statements[0]
    if not isinstance(root, exp.Select | exp.SetOperation):
        raise SqlRejectedError("only SELECT is allowed")
    return root


def _views(root: exp.Expression, allowed: set[str]) -> list[str]:
    ctes = {cte.alias_or_name.lower() for cte in root.find_all(exp.CTE)}
    used: list[str] = []
    for table in root.find_all(exp.Table):
        if not isinstance(table.this, exp.Identifier) or table.db or table.catalog:
            raise SqlRejectedError("table functions, files and schema names are not allowed")
        name = table.name.lower()
        if name in ctes:
            continue
        if name not in allowed:
            raise SqlRejectedError(f"table {table.name!r} is not available")
        if name not in used:
            used.append(name)
    return used


def _check_own_function(node: exp.Anonymous) -> None:
    arguments = ALLOWED_FUNCTIONS.get(node.name.lower())
    if arguments is None:
        raise SqlRejectedError(f"function {node.name!r} is not allowed")
    if len(node.expressions) != arguments:
        raise SqlRejectedError(f"function {node.name!r} takes {arguments} argument(s)")


def _check_functions(root: exp.Expression) -> None:
    # sqlglot knows the normal SQL functions by type. An unknown name (read_csv, current_setting,
    # duckdb_tables ...) is `Anonymous`, and we refuse it.
    for node in root.walk():
        if isinstance(node, exp.Anonymous):
            _check_own_function(node)
        if isinstance(node, exp.Command | exp.Pragma | exp.Set | exp.Attach):
            raise SqlRejectedError("only SELECT is allowed")
        if isinstance(node, exp.Unnest | exp.GenerateSeries | exp.Repeat):
            raise SqlRejectedError("functions that make data out of nothing are not allowed")
        if isinstance(node, exp.With) and node.args.get("recursive"):
            raise SqlRejectedError("recursive queries are not allowed")


def _cap_limit(root: exp.Expression, cap: int) -> None:
    limit = root.args.get("limit")
    options = limit.args.get("limit_options") if limit is not None else None
    if limit is not None and (options is not None or limit.args.get("expressions")):
        raise SqlRejectedError("only a plain LIMIT is allowed")
    current = limit.expression if limit is not None else None
    if isinstance(current, exp.Literal) and current.is_int and int(current.name) <= cap:
        return
    root.set("limit", exp.Limit(expression=exp.Literal.number(cap)))


def guard(sql: str, allowed_views: set[str], row_cap: int = ROW_CAP) -> GuardedSql:
    """Return the checked SQL, or raise `SqlRejectedError`. Nothing runs here."""
    root = _parse(sql)
    _check_functions(root)
    views = _views(root, {v.lower() for v in allowed_views})
    _cap_limit(root, row_cap)
    return GuardedSql(sql=root.sql(dialect=_DIALECT, comments=False), views=views)
