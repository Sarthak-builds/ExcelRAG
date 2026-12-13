import json

from excelrag.access.rule import SearchFilter
from excelrag.core.tracing import Tracing
from excelrag.db.snapshot_column import SnapshotColumn
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.generation import decline as reasons
from excelrag.features.query.orchestration.query_graph import QueryNodes, build_query_graph
from excelrag.features.query.orchestration.state import QueryState, Update
from excelrag.features.query.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.features.query.retrieval.retriever import RetrievalResult, Retriever
from excelrag.features.query.routing.plan import QueryPlan, make_plan
from excelrag.features.query.routing.router import Router
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.base import LLMResult
from excelrag.llm.fake import FakeLLM

USER = SearchFilter(tenant_id="acme", groups=["finance"])
TABLE = TableInfo(
    view_name="gst__sales", workbook_name="gst.xlsx", version=1, sheet="Sales",
    table_id="t1", parquet_path="x.parquet", n_rows=3,
    columns=[SnapshotColumn(name="taxable", raw="Taxable", canonical=None, dtype="number")],
)  # fmt: skip
PLAN = json.dumps(
    {"tables": ["gst__sales", "secret__payroll"], "filters": ["March"], "steps": ["sum taxable"]}
)


class _Log(FakeLLM):
    def __init__(self, replies: list[str]) -> None:
        super().__init__(replies)
        self.prompts: list[str] = []

    async def complete(self, messages, schema=None) -> LLMResult:  # type: ignore[no-untyped-def]
        self.prompts.append(messages[-1].content)
        return await super().complete(messages, schema)


async def test_plan_keeps_only_tables_the_user_may_read() -> None:
    plan, _ = await make_plan(FakeLLM([PLAN]), "total taxable in March", [TABLE])
    assert plan is not None
    assert plan.tables == ["gst__sales"]


async def test_plan_is_none_when_model_reply_is_not_json() -> None:
    plan, _ = await make_plan(FakeLLM(["no"]), "q", [TABLE])
    assert plan is None


async def test_plan_is_none_when_user_has_no_tables() -> None:
    plan, _ = await make_plan(FakeLLM([]), "q", [])
    assert plan is None


def _graph(llm: _Log, enabled: bool):  # type: ignore[no-untyped-def]
    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return [TABLE]

    def answer(state: QueryState) -> Update:
        return {"result": reasons.decline("stub")}

    nodes = QueryNodes(
        Router(None), _NoSearch(), llm, tables_for, None, Tracing(), plan_enabled=enabled
    )
    return build_query_graph(nodes, answer)


class _NoSearch(Retriever):
    def __init__(self) -> None:
        super().__init__(FakeEmbedder(8), FakeVectorIndex([]), FakeKeywordIndex([]))

    async def search(self, question: str, user: SearchFilter) -> RetrievalResult:
        raise AssertionError("an AGGREGATE question must not search")


async def test_no_plan_call_is_made_when_plan_is_off() -> None:
    llm = _Log(["not sql"] * 2)  # the SQL tool fails twice: only the call count matters
    state = await _graph(llm, False).ainvoke(QueryState(question="total taxable?", user=USER))
    assert QueryState.model_validate(state).plan is None
    assert all("PLAN" not in p for p in llm.prompts)


async def test_plan_is_stored_and_given_to_sql_tool_when_plan_is_on() -> None:
    llm = _Log([PLAN, "not sql", "not sql"])
    state = QueryState.model_validate(
        await _graph(llm, True).ainvoke(QueryState(question="total taxable?", user=USER))
    )
    assert isinstance(state.plan, QueryPlan)
    assert any("PLAN" in p and "sum taxable" in p for p in llm.prompts[1:])


async def test_question_goes_on_without_plan_when_planning_fails() -> None:
    llm = _Log(["garbage", "not sql", "not sql"])
    state = QueryState.model_validate(
        await _graph(llm, True).ainvoke(QueryState(question="total taxable?", user=USER))
    )
    assert state.plan is None
    assert state.sql_ok is False


async def test_plan_never_enters_the_sources() -> None:
    llm = _Log([PLAN, "not sql", "not sql"])
    state = QueryState.model_validate(
        await _graph(llm, True).ainvoke(QueryState(question="total taxable?", user=USER))
    )
    assert all("sum taxable" not in s.text for s in state.sources)
