import json

from excelrag.core.tracing import Tracing
from excelrag.generation import decline as reasons
from excelrag.indexing.embedder import FakeEmbedder
from excelrag.llm.fake import FakeLLM
from excelrag.orchestration.query_graph import QueryNodes, build_query_graph
from excelrag.orchestration.state import QueryState, Update
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.retrieval.retriever import RetrievalResult, Retriever
from excelrag.routing.router import Router
from excelrag.tools.sql.catalog import TableInfo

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
