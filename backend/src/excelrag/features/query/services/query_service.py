from typing import Any

from pydantic import BaseModel

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import GraphStateError
from excelrag.core.tracing import Tracing
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.orchestration.query_graph import (
    QueryNodes,
    TablesFor,
    build_query_graph,
)
from excelrag.features.query.orchestration.state import QueryState
from excelrag.features.query.retrieval.retriever import RetrievalResult, Retriever
from excelrag.features.query.routing.router import RouteDecision, Router
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.features.query.sql.executor import SqlLimits
from excelrag.llm.base import LLMClient


class QueryOutcome(BaseModel):
    result: AnswerResult
    route: RouteDecision
    found: RetrievalResult | None = None  # the search, when one ran (the eval scores its stages)
    sql_ok: bool | None = None  # None: no SQL was tried


class QueryService:
    """Route the question, then use the search, the SQL tool, or both (architecture §9).
    The flow is the `query_graph`; this class sets the input and reads the final state."""

    def __init__(
        self,
        router: Router,
        retriever: Retriever,
        answers: AnswerService,
        sql_llm: LLMClient,
        tables_for: TablesFor,
        limits: SqlLimits | None = None,
        tracing: Tracing | None = None,
        plan_enabled: bool = False,
    ) -> None:
        self._tracing = tracing or Tracing()
        nodes = QueryNodes(
            router, retriever, sql_llm, tables_for, limits, self._tracing, plan_enabled
        )
        self._graph: Any = build_query_graph(nodes, answers.graph)

    async def answer(self, question: str, user: SearchFilter) -> QueryOutcome:
        with self._tracing.span("query") as span:
            text = self._tracing.text(question)
            if text is not None:
                span.set_attribute("excelrag.question", text)
            state = QueryState(question=question, user=user)
            final = QueryState.model_validate(await self._graph.ainvoke(state))
            outcome = _outcome(final)
            span.set_attribute("excelrag.route", outcome.route.route)
            span.set_attribute("excelrag.declined", outcome.result.declined)
            if outcome.result.cost_usd is not None:
                span.set_attribute("excelrag.cost_usd", float(outcome.result.cost_usd))
            return outcome


def _outcome(final: QueryState) -> QueryOutcome:
    if final.result is None or final.route is None:
        raise GraphStateError("the query graph ended without a route or a result")
    return QueryOutcome(
        result=final.result,
        route=final.route,
        found=final.found,
        sql_ok=final.sql_ok,
    )
