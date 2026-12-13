import json
from pathlib import Path

from excelrag.access.rule import SearchFilter
from excelrag.core.tracing import Tracing
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.generation import decline as reasons
from excelrag.features.query.orchestration.query_graph import QueryNodes, build_query_graph
from excelrag.features.query.orchestration.state import QueryState, Update
from excelrag.features.query.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.features.query.retrieval.retriever import RetrievalResult, Retriever
from excelrag.features.query.routing.router import Router
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM
from tests.unit.features.query.sql.test_executor import _tables

USER = SearchFilter(tenant_id="acme", groups=["finance"])


class CountingRetriever(Retriever):
    """A real Retriever that records its calls and returns no hits."""

    def __init__(self) -> None:
        super().__init__(FakeEmbedder(8), FakeVectorIndex([]), FakeKeywordIndex([]))
        self.searches = 0

    async def search(self, question: str, user: SearchFilter) -> RetrievalResult:
        self.searches += 1
        return RetrievalResult(stages={"final": []})


class Run:
    def __init__(self, router: Router | None = None) -> None:
        self.retriever = CountingRetriever()
        self.tables_calls = 0
        self.answered = 0

        async def tables_for(user: SearchFilter) -> list[TableInfo]:
            self.tables_calls += 1
            return []  # no table: the SQL branch ends with the reason `no_tables`

        def answer(state: QueryState) -> Update:
            self.answered += 1  # stands in for `answer_graph`: only the routing is tested here
            return {"result": reasons.decline("stub")}

        nodes = QueryNodes(
            router or Router(None), self.retriever, FakeLLM([]), tables_for, None, Tracing()
        )
        self._graph = build_query_graph(nodes, answer)

    async def ask(self, question: str) -> QueryState:
        state = QueryState(question=question, user=USER)
        return QueryState.model_validate(await self._graph.ainvoke(state))


async def test_lookup_question_searches_and_never_calls_sql() -> None:
    run = Run()
    await run.ask("Amount of INV/24-25/0001?")
    assert (run.retriever.searches, run.tables_calls) == (1, 0)


async def test_aggregate_question_calls_sql_and_never_searches() -> None:
    run = Run()
    final = await run.ask("What is the total amount?")
    assert (run.retriever.searches, run.tables_calls) == (0, 1)
    assert final.result is not None
    assert (
        final.result.decline_reason == "no_tables"
    )  # no source: the graph stops before the answer
    assert run.answered == 0


async def test_hybrid_question_runs_both_branches_and_assembles_once() -> None:
    run = Run()
    final = await run.ask("INV/24-25/0001 amount and the total amount?")
    assert (run.retriever.searches, run.tables_calls) == (1, 1)
    assert final.route is not None
    assert final.route.route == "HYBRID"


async def test_out_of_scope_question_declines_without_search_or_sql() -> None:
    reply = json.dumps({"route": "OUT_OF_SCOPE", "confidence": 0.95, "reason": "weather"})
    run = Run(Router(FakeLLM([reply])))
    final = await run.ask("What is the weather in Indore?")
    assert (run.retriever.searches, run.tables_calls, run.answered) == (0, 0, 0)
    assert final.result is not None
    assert final.result.decline_reason == "out_of_scope"


async def test_aggregate_question_declines_when_the_sql_finds_no_matching_rows(
    tmp_path: Path,
) -> None:
    # SUM over no rows is NULL. "The total is NULL" is not an answer: the data has none.
    plan = json.dumps(
        {"sql": "SELECT SUM(amount) FROM shop__sales WHERE amount > 9999", "tables_used": []}
    )
    tables = _tables(tmp_path, [["a", 100], ["b", 250]])

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return tables

    def answer(state: QueryState) -> Update:
        raise AssertionError("no row matched: the answer step must not run")

    nodes = QueryNodes(
        Router(None), CountingRetriever(), FakeLLM([plan]), tables_for, None, Tracing()
    )
    graph = build_query_graph(nodes, answer)
    final = QueryState.model_validate(
        await graph.ainvoke(QueryState(question="What is the total amount?", user=USER))
    )
    assert final.result is not None
    assert final.result.decline_reason == "no_matching_rows"


async def test_aggregate_question_is_answered_when_the_count_is_zero(tmp_path: Path) -> None:
    # COUNT over no rows is 0, a real answer: only an all-NULL result means "no data".
    plan = json.dumps(
        {"sql": "SELECT COUNT(*) FROM shop__sales WHERE amount > 9999", "tables_used": []}
    )
    tables = _tables(tmp_path, [["a", 100]])

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return tables

    def answer(state: QueryState) -> Update:
        return {"result": reasons.decline("stub")}

    nodes = QueryNodes(
        Router(None), CountingRetriever(), FakeLLM([plan]), tables_for, None, Tracing()
    )
    final = QueryState.model_validate(
        await build_query_graph(nodes, answer).ainvoke(
            QueryState(question="How many invoices are above 9999?", user=USER)
        )
    )
    assert final.sql is not None
    assert final.sql.result.rows == [[0]]


def test_sql_ok_is_none_when_the_sql_tool_did_not_run() -> None:
    assert QueryState(question="q").sql_ok is None


def test_sql_ok_is_false_when_the_sql_tool_ran_and_gave_no_result() -> None:
    assert QueryState(question="q", sql_failure=reasons.SQL_FAILED).sql_ok is False
