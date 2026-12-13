import json
from pathlib import Path

from excelrag.access.rule import SearchFilter
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.routing.router import Router
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.features.query.services.query_service import QueryService
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM
from tests.unit.features.query.sql.test_executor import _tables

EMBEDDER = FakeEmbedder(16)
USER = SearchFilter(tenant_id="acme", groups=["finance"])
ROW_TEXT = "Row 2: Item: a | Amount: 100"


def _plan(sql: str) -> str:
    return json.dumps({"sql": sql, "tables_used": [], "explanation": "e"})


def _answer(text: str, source: str, value: str) -> str:
    claim = {"text": "t", "sources": [source], "values": [value]}
    return json.dumps(
        {"answer": text, "claims": [claim], "declined": False, "decline_reason": None}
    )


def _service(
    llm: FakeLLM,
    tmp_path: Path,
    tables: bool = True,
    seen: list[SearchFilter] | None = None,
    router: Router | None = None,
) -> QueryService:
    hit = Hit(chunk_id="c1", workbook_id="w", workbook_name="Shop.xlsx", sheet="Sales",
              row_start=2, row_end=2, text=ROW_TEXT, score=0.0)  # fmt: skip
    entries = [FakeEntry(hit=hit, vector=EMBEDDER.embed([ROW_TEXT])[0], tenant_id="acme",
                         access_groups=["finance"], is_current=True)]  # fmt: skip
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    found: list[TableInfo] = _tables(tmp_path, [["a", 100], ["b", 250]]) if tables else []

    async def permitted(user: SearchFilter) -> list[TableInfo]:
        if seen is not None:
            seen.append(user)
        return found

    return QueryService(
        router or Router(None), retriever, AnswerService(retriever, llm), llm, permitted
    )


async def test_aggregate_question_gets_the_exact_sql_number_and_cites_sql(tmp_path: Path) -> None:
    llm = FakeLLM(
        [_plan("SELECT SUM(amount) FROM shop__sales"), _answer("Total is 350 [SQL]", "SQL", "350")]
    )
    outcome = await _service(llm, tmp_path).answer("What is the total amount?", USER)
    assert outcome.route.route == "AGGREGATE"
    assert (outcome.result.declined, outcome.result.text) == (False, "Total is 350 [SQL]")
    assert [s.label for s in outcome.result.sources] == ["SQL"]
    assert outcome.sql_ok is True


async def test_aggregate_question_declines_when_sql_fails_twice(tmp_path: Path) -> None:
    llm = FakeLLM(
        [_plan("DROP TABLE x"), _plan("SELECT * FROM missing")]
    )  # no answer call is scripted
    outcome = await _service(llm, tmp_path).answer("What is the total amount?", USER)
    assert (outcome.result.declined, outcome.result.decline_reason) == (True, "sql_failed")
    assert outcome.sql_ok is False


async def test_aggregate_question_declines_when_user_may_read_no_table(tmp_path: Path) -> None:
    outcome = await _service(FakeLLM([]), tmp_path, tables=False).answer(
        "What is the total amount?", USER
    )
    assert (outcome.result.declined, outcome.result.decline_reason) == (True, "no_tables")


async def test_lookup_question_never_calls_the_sql_tool(tmp_path: Path) -> None:
    llm = FakeLLM(
        [_answer("Amount is 100 [S1]", "S1", "100")]
    )  # one reply: any SQL call would fail
    outcome = await _service(llm, tmp_path).answer("Amount of INV/24-25/0001?", USER)
    assert outcome.route.route == "LOOKUP"
    assert outcome.result.text == "Amount is 100 [S1]"
    assert outcome.sql_ok is None


async def test_hybrid_question_puts_rows_and_sql_result_in_one_prompt(tmp_path: Path) -> None:
    prompts: list[str] = []

    class Spy(FakeLLM):
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            prompts.append("\n".join(m.content for m in messages))
            return await super().complete(messages, schema)

    llm = Spy(
        [
            _plan("SELECT SUM(amount) FROM shop__sales"),
            json.dumps(
                {
                    "answer": "100 and 350 [S1] [SQL]",
                    "declined": False,
                    "decline_reason": None,
                    "claims": [
                        {"text": "row", "sources": ["S1"], "values": ["100"]},
                        {"text": "total", "sources": ["SQL"], "values": ["350"]},
                    ],
                }
            ),
        ]
    )
    outcome = await _service(llm, tmp_path).answer(
        "INV/24-25/0001 amount and the total amount?", USER
    )
    assert outcome.route.route == "HYBRID"
    assert 'id="S1"' in prompts[1]
    assert 'id="SQL"' in prompts[1]


async def test_hybrid_question_continues_with_rows_when_sql_fails(tmp_path: Path) -> None:
    llm = FakeLLM(
        [_plan("DROP TABLE x"), _plan("SELECT * FROM missing"), _answer("100 [S1]", "S1", "100")]
    )
    outcome = await _service(llm, tmp_path).answer(
        "INV/24-25/0001 amount and the total amount?", USER
    )
    assert outcome.result.declined is False
    assert outcome.sql_ok is False


async def test_tables_are_looked_up_with_the_users_filter(tmp_path: Path) -> None:
    seen: list[SearchFilter] = []
    llm = FakeLLM([_plan("SELECT COUNT(*) FROM shop__sales"), _answer("2 [SQL]", "SQL", "2")])
    await _service(llm, tmp_path, seen=seen).answer("How many rows?", USER)
    assert seen == [USER]


async def test_out_of_scope_question_declines_without_any_search(tmp_path: Path) -> None:
    model = json.dumps({"route": "OUT_OF_SCOPE", "confidence": 0.95, "reason": "weather"})
    hit_llm = FakeLLM([model])
    service = _service(hit_llm, tmp_path, router=Router(hit_llm))
    outcome = await service.answer("What is the weather in Indore?", USER)
    assert (outcome.result.declined, outcome.result.decline_reason) == (True, "out_of_scope")
