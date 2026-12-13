from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Literal

import structlog
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import GraphStateError, SqlGenerationError
from excelrag.core.tracing import Tracing
from excelrag.features.query.generation import decline as reasons
from excelrag.features.query.generation.attempt import add_usage
from excelrag.features.query.generation.prompt import to_sources
from excelrag.features.query.orchestration.state import QueryState, Update
from excelrag.features.query.retrieval.retriever import FINAL_STAGE, Retriever
from excelrag.features.query.routing.plan import make_plan
from excelrag.features.query.routing.router import Router
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.executor import SqlLimits
from excelrag.features.query.sql.generate import run_sql_tool
from excelrag.features.query.sql.source import sql_source
from excelrag.llm.base import LLMClient

log = structlog.get_logger()
TablesFor = Callable[[SearchFilter], Awaitable[list[TableInfo]]]
Branch = Literal["decline_scope", "retrieve", "sql"]


class QueryNodes:
    """The nodes of `query_graph`. They call the router, the search and the SQL tool; they decide
    nothing about the answer (that is `answer_graph`, used here as one node)."""

    def __init__(
        self,
        router: Router,
        retriever: Retriever,
        sql_llm: LLMClient,
        tables_for: TablesFor,
        limits: SqlLimits | None,
        tracing: Tracing,
        plan_enabled: bool = False,
    ) -> None:
        self._router, self._retriever, self._sql_llm = router, retriever, sql_llm
        self._tables_for, self._limits, self._tracing = tables_for, limits, tracing
        self.plan_enabled = plan_enabled

    async def route(self, state: QueryState) -> Update:
        with self._tracing.span("route"):
            return {"route": await self._router.route(state.question)}

    async def plan(self, state: QueryState) -> Update:
        """One planning call for a question that needs SQL. A failed plan is no plan: the flow goes
        on without it. The plan is a hint for the SQL tool and a span; it is never a source."""
        if state.user is None:
            raise GraphStateError("a plan needs a user")
        with self._tracing.span("plan"):
            plan, usage = await make_plan(
                self._sql_llm, state.question, await self._tables_for(state.user)
            )
        return {"plan": plan, "usage": add_usage(state.usage, usage)}

    def decline_scope(self, state: QueryState) -> Update:
        return {"result": reasons.decline(reasons.OUT_OF_SCOPE)}

    async def retrieve(self, state: QueryState) -> Update:
        if state.user is None:
            raise GraphStateError("a search needs a user")  # the API always sets it
        return {"found": await self._retriever.search(state.question, state.user)}

    async def sql(self, state: QueryState) -> Update:
        """Expected failures are written to the state, never raised: the join must always run."""
        if state.user is None:
            raise GraphStateError("the SQL tool needs a user")
        tables = await self._tables_for(state.user)
        if not tables:
            return {"sql_failure": reasons.NO_TABLES}
        try:
            outcome = await run_sql_tool(
                self._sql_llm,
                state.question,
                tables,
                self._limits,
                self._tracing,
                state.plan.as_text() if state.plan else "",
            )
        except SqlGenerationError as error:
            log.warning("sql_failed", error=str(error))
            return {"sql_failure": reasons.SQL_FAILED}
        if outcome.result.is_empty:
            # "The total is NULL" would pass the verifier. Declining is the honest answer.
            return {
                "sql_failure": reasons.NO_MATCHING_ROWS,
                "usage": add_usage(state.usage, outcome.usage),
            }
        return {"sql": outcome}

    def assemble(self, state: QueryState) -> Update:
        """Join the branches: row-groups first, then the SQL result. An AGGREGATE question with
        no SQL result has nothing to answer from, so it declines here with the SQL reason."""
        final = state.found.stages[FINAL_STAGE] if state.found else []
        sources = to_sources(final)
        if state.sql is not None:
            sources.append(sql_source(state.sql))
        update: Update = {
            "sources": sources,
            # τ judges row-groups only when no SQL result stands beside them (architecture §10.3)
            "top_score": final[0].score if final and state.sql is None else None,
            "usage": add_usage(state.usage, state.sql.usage) if state.sql else state.usage,
        }
        if state.route is not None and state.route.route == "AGGREGATE" and not sources:
            update["result"] = reasons.decline(state.sql_failure or reasons.SQL_FAILED)
        return update


def _branches(state: QueryState) -> Sequence[Branch]:
    """LOOKUP: search. AGGREGATE: SQL. HYBRID: both at the same time. Out of scope: stop."""
    route = state.route.route if state.route else "HYBRID"
    if route == "OUT_OF_SCOPE":
        return ["decline_scope"]
    if route == "LOOKUP":
        return ["retrieve"]
    if route == "AGGREGATE":
        return ["sql"]
    return ["retrieve", "sql"]


def _after_route_with_plan(
    state: QueryState,
) -> Sequence[Literal["plan", "decline_scope", "retrieve", "sql"]]:
    """With planning on, a question that needs SQL is planned first; other routes are as before."""
    route = state.route.route if state.route else "HYBRID"
    return ["plan"] if route in ("AGGREGATE", "HYBRID") else _branches(state)


def _after_assemble(state: QueryState) -> Literal["answer", "__end__"]:
    return "__end__" if state.result is not None else "answer"


def build_query_graph(
    nodes: QueryNodes, answer_graph: Any
) -> CompiledStateGraph[QueryState, Any, QueryState, Any]:
    graph = StateGraph(QueryState)
    graph.add_node("route", nodes.route)
    graph.add_node("decline_scope", nodes.decline_scope)
    graph.add_node("retrieve", nodes.retrieve)
    graph.add_node("sql", nodes.sql)
    graph.add_node("plan", nodes.plan)
    graph.add_node("assemble", nodes.assemble)
    graph.add_node("answer", answer_graph)  # a subgraph: the retry loop lives there
    graph.add_edge(START, "route")
    graph.add_conditional_edges(
        "route", _after_route_with_plan if nodes.plan_enabled else _branches
    )
    graph.add_conditional_edges("plan", _branches)  # the plan feeds the same branches
    # Both branches start in the same step, so `assemble` runs once, after the slower one.
    graph.add_edge("retrieve", "assemble")
    graph.add_edge("sql", "assemble")
    graph.add_edge("decline_scope", END)
    graph.add_conditional_edges("assemble", _after_assemble, {"answer": "answer", "__end__": END})
    graph.add_edge("answer", END)
    return graph.compile()
