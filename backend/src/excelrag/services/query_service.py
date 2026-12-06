from collections.abc import Awaitable, Callable

import structlog
from pydantic import BaseModel

from excelrag.core.errors import SqlGenerationError
from excelrag.core.tracing import Tracing
from excelrag.generation import decline as reasons
from excelrag.generation.prompt import PromptSource, to_sources
from excelrag.generation.result import AnswerResult
from excelrag.llm.base import LLMClient, Usage
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.retriever import FINAL_STAGE, RetrievalResult, Retriever
from excelrag.routing.router import RouteDecision, Router
from excelrag.services.answer_service import AnswerService
from excelrag.tools.sql.catalog import TableInfo
from excelrag.tools.sql.executor import SqlLimits
from excelrag.tools.sql.generate import SqlOutcome, run_sql_tool
from excelrag.tools.sql.render import render_result

log = structlog.get_logger()
TablesFor = Callable[[SearchFilter], Awaitable[list[TableInfo]]]


class QueryOutcome(BaseModel):
    result: AnswerResult
    route: RouteDecision
    found: RetrievalResult | None = None  # the search, when one ran (the eval scores its stages)
    sql_ok: bool | None = None  # None: no SQL was tried


def sql_source(outcome: SqlOutcome) -> PromptSource:
    """The SQL result as a source `[SQL]`: the verifier checks answer numbers against it."""
    return PromptSource(
        label="SQL",
        kind="sql",
        workbook_name="SQL result",
        sheet=", ".join(outcome.result.views),
        text=render_result(outcome.result, outcome.rows_by_view),
    )


class QueryService:
    """Route the question, then use the search, the SQL tool, or both (architecture §9)."""

    def __init__(
        self,
        router: Router,
        retriever: Retriever,
        answers: AnswerService,
        sql_llm: LLMClient,
        tables_for: TablesFor,
        limits: SqlLimits | None = None,
        tracing: Tracing | None = None,
    ) -> None:
        self._router = router
        self._retriever = retriever
        self._answers = answers
        self._sql_llm = sql_llm
        self._tables_for = tables_for
        self._limits = limits
        self._tracing = tracing or Tracing()

    async def answer(self, question: str, user: SearchFilter) -> QueryOutcome:
        with self._tracing.span("query") as span:
            text = self._tracing.text(question)
            if text is not None:
                span.set_attribute("excelrag.question", text)
            outcome = await self._answer(question, user)
            result = outcome.result
            span.set_attribute("excelrag.route", outcome.route.route)
            span.set_attribute("excelrag.declined", result.declined)
            if result.cost_usd is not None:
                span.set_attribute("excelrag.cost_usd", float(result.cost_usd))
            return outcome

    async def _answer(self, question: str, user: SearchFilter) -> QueryOutcome:
        with self._tracing.span("route"):
            route = await self._router.route(question)
        if route.route == "OUT_OF_SCOPE":
            return QueryOutcome(result=reasons.decline(reasons.OUT_OF_SCOPE), route=route)
        found = None if route.route == "AGGREGATE" else await self._retriever.search(question, user)
        sql = None if route.route == "LOOKUP" else await self._try_sql(question, user)
        sources = to_sources(found.stages[FINAL_STAGE]) if found else []
        if sql is not None and sql[0] is not None:
            sources.append(sql_source(sql[0]))
        if route.route == "AGGREGATE" and not sources:
            reason = (
                reasons.NO_TABLES if sql and sql[1] == reasons.NO_TABLES else reasons.SQL_FAILED
            )
            return QueryOutcome(result=reasons.decline(reason), route=route, sql_ok=False)
        spent = sql[0].usage if sql is not None and sql[0] is not None else Usage()
        result = await self._answers.answer_from_sources(question, sources, extra_usage=spent)
        return QueryOutcome(
            result=result,
            route=route,
            found=found,
            sql_ok=None if sql is None else sql[0] is not None,
        )

    async def _try_sql(self, question: str, user: SearchFilter) -> tuple[SqlOutcome | None, str]:
        """(outcome, reason). The reason is set when no outcome came."""
        tables = await self._tables_for(user)
        if not tables:
            return None, reasons.NO_TABLES
        try:
            outcome = await run_sql_tool(
                self._sql_llm, question, tables, self._limits, self._tracing
            )
            return outcome, ""
        except SqlGenerationError as error:
            log.warning("sql_failed", error=str(error))
            return None, reasons.SQL_FAILED
