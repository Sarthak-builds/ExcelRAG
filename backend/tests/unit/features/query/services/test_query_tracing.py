import json
from pathlib import Path

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from excelrag.access.rule import SearchFilter
from excelrag.core.tracing import Tracing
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
PLAN = json.dumps(
    {"sql": "SELECT SUM(amount) FROM shop__sales", "tables_used": [], "explanation": "e"}
)
ANSWER = json.dumps(
    {
        "answer": "Total 350 [SQL]",
        "declined": False,
        "decline_reason": None,
        "claims": [{"text": "t", "sources": ["SQL"], "values": ["350"]}],
    }
)


def _service(
    tmp_path: Path, content: bool = False, replies: list[str] | None = None
) -> tuple[QueryService, InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracing = Tracing(provider.get_tracer("test"), content=content)
    text = "Row 2: Item: a | Amount: 100"
    hit = Hit(
        chunk_id="c",
        workbook_id="w",
        workbook_name="Shop.xlsx",
        sheet="Sales",
        row_start=2,
        row_end=2,
        text=text,
        score=0.0,
    )
    entries = [
        FakeEntry(
            hit=hit,
            vector=EMBEDDER.embed([text])[0],
            tenant_id="acme",
            access_groups=["finance"],
            is_current=True,
        )
    ]
    retriever = Retriever(
        EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries), tracing=tracing
    )
    llm = FakeLLM(replies if replies is not None else [PLAN, ANSWER])
    tables = _tables(tmp_path, [["a", 100], ["b", 250]])

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return tables

    service = QueryService(
        Router(None),
        retriever,
        AnswerService(retriever, llm, model="m", tracing=tracing),
        llm,
        tables_for,
        tracing=tracing,
    )
    return service, exporter


async def test_query_makes_one_trace_with_the_expected_spans(tmp_path: Path) -> None:
    service, exporter = _service(tmp_path)
    await service.answer("What is the total amount?", USER)
    names = {s.name for s in exporter.get_finished_spans()}
    assert {
        "query",
        "route",
        "sql.generate",
        "sql.guard",
        "sql.execute",
        "llm.generate",
        "verify",
    } <= names
    assert len({s.context.trace_id for s in exporter.get_finished_spans()}) == 1


async def test_query_span_has_route_declined_and_model_attributes(tmp_path: Path) -> None:
    service, exporter = _service(tmp_path)
    await service.answer("What is the total amount?", USER)
    spans = {s.name: s for s in exporter.get_finished_spans()}
    assert spans["query"].attributes is not None
    assert spans["query"].attributes["excelrag.route"] == "AGGREGATE"
    assert spans["query"].attributes["excelrag.declined"] is False
    assert spans["llm.generate"].attributes is not None
    assert spans["llm.generate"].attributes["gen_ai.request.model"] == "m"


async def test_question_text_is_not_in_any_span_by_default(tmp_path: Path) -> None:
    service, exporter = _service(tmp_path)
    await service.answer("What is the total amount? call 9876543210", USER)
    for span in exporter.get_finished_spans():
        assert "9876543210" not in str(dict(span.attributes or {}))


async def test_question_text_is_in_the_query_span_redacted_when_content_is_on(
    tmp_path: Path,
) -> None:
    service, exporter = _service(tmp_path, content=True)
    await service.answer("What is the total amount? call 9876543210", USER)
    query = next(s for s in exporter.get_finished_spans() if s.name == "query")
    assert query.attributes is not None
    assert query.attributes["excelrag.question"] == "What is the total amount? call [PHONE]"


async def test_search_spans_are_made_for_a_lookup_question(tmp_path: Path) -> None:
    lookup_answer = json.dumps(
        {
            "answer": "100 [S1]",
            "declined": False,
            "decline_reason": None,
            "claims": [{"text": "t", "sources": ["S1"], "values": ["100"]}],
        }
    )
    service, exporter = _service(tmp_path, replies=[lookup_answer])
    await service.answer("Amount of INV/24-25/0001?", USER)
    names = {s.name for s in exporter.get_finished_spans()}
    assert {"retrieve", "retrieve.vector", "retrieve.bm25", "retrieve.rrf"} <= names
