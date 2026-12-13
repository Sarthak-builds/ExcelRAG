from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from excelrag.core.tracing import Tracing
from excelrag.features.query.orchestration.query_graph import TablesFor
from excelrag.features.query.retrieval.retriever import FINAL_STAGE, Retriever
from excelrag.features.query.sql.context import schema_context
from excelrag.features.query.sql.executor import SqlLimits
from excelrag.features.query.sql.generate import run_sql_tool
from excelrag.llm.base import LLMClient
from excelrag.mcp_server.auth import UserProvider

MAX_ROWS_BACK = 50  # an MCP client reads the result in its own prompt: keep it small


class RowHit(BaseModel):
    workbook: str
    sheet: str
    row_start: int
    row_end: int
    version: int
    text: str


class WorkbookInfo(BaseModel):
    workbook: str
    sheet: str
    version: int
    rows: int


class SqlAnswer(BaseModel):
    sql: str = ""
    columns: list[str] = []
    rows: list[list[str | int | float | bool | None]] = []
    truncated: bool = False
    note: str = ""


def jsonable(value: object) -> str | int | float | bool | None:
    """Money and dates leave as exact text: a float would round a rupee amount."""
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, Decimal | date):
        return str(value)
    return str(value)


class ExcelRagTools:
    """The read-only tools of the MCP server (ADR-0010). Each call runs as the current caller,
    read again on every call. Tenant and groups reach the SQL of the search and the tables lookup,
    the same way as in the API. No tool writes, uploads or deletes (CLAUDE.md §10)."""

    def __init__(
        self,
        user_for: UserProvider,
        retriever: Retriever,
        sql_llm: LLMClient,
        tables_for: TablesFor,
        limits: SqlLimits | None,
        tracing: Tracing,
    ) -> None:
        self._user_for, self._retriever, self._sql_llm = user_for, retriever, sql_llm
        self._tables_for, self._limits, self._tracing = tables_for, limits, tracing

    async def search_rows(self, question: str) -> list[RowHit]:
        found = await self._retriever.search(question, self._user_for())
        return [
            RowHit(
                workbook=h.workbook_name,
                sheet=h.sheet,
                row_start=h.row_start,
                row_end=h.row_end,
                version=h.version,
                text=h.text,
            )
            for h in found.stages[FINAL_STAGE]
        ]

    async def list_workbooks(self) -> list[WorkbookInfo]:
        return [
            WorkbookInfo(workbook=t.workbook_name, sheet=t.sheet, version=t.version, rows=t.n_rows)
            for t in await self._tables_for(self._user_for())
        ]

    async def get_schema(self, workbook: str) -> str:
        tables = [
            t for t in await self._tables_for(self._user_for()) if t.workbook_name == workbook
        ]
        if not tables:
            return f"There is no workbook named {workbook!r} that you can read."
        return schema_context(tables)

    async def run_sql(self, question: str) -> SqlAnswer:
        tables = await self._tables_for(self._user_for())
        if not tables:
            return SqlAnswer(note="You have no tables to query.")
        outcome = await run_sql_tool(self._sql_llm, question, tables, self._limits, self._tracing)
        result = outcome.result
        return SqlAnswer(
            sql=result.sql,
            columns=result.columns,
            rows=[[jsonable(v) for v in row] for row in result.rows[:MAX_ROWS_BACK]],
            truncated=result.truncated or len(result.rows) > MAX_ROWS_BACK,
        )
