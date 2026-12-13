import json

from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.evaluate.eval.answer_pipeline import build_answer_pipeline
from excelrag.features.evaluate.eval.pipeline import User
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.llm.fake import FakeLLM

EMBEDDER = FakeEmbedder(16)
REPLY = json.dumps(
    {"answer": "Stock is 2837 [S1]", "declined": False, "decline_reason": None,
     "claims": [{"text": "s", "sources": ["S1"], "values": ["2837"]}]}
)  # fmt: skip


def _pipeline(entries: list[FakeEntry], replies: list[str]):  # type: ignore[no-untyped-def]
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    service = AnswerService(retriever, FakeLLM(replies))
    return build_answer_pipeline(
        retriever, service, {"w-uuid": "v2/Stock.xlsx"}.__getitem__, "acme"
    )


def _entry(groups: list[str]) -> FakeEntry:
    text = "Row 12: Item: Bolt | Stock: 2837"
    hit = Hit(chunk_id="c1", workbook_id="w-uuid", workbook_name="Stock.xlsx", sheet="Stock",
              row_start=12, row_end=12, text=text, score=0.0)  # fmt: skip
    return FakeEntry(hit=hit, vector=EMBEDDER.embed([text])[0], tenant_id="acme",
                     access_groups=groups, is_current=True)  # fmt: skip


async def test_pipeline_gives_answer_stages_and_prompt_sources_with_file_paths() -> None:
    result = await _pipeline([_entry(["finance"])], [REPLY])(
        "stock of bolt", User(groups=["finance"])
    )
    assert result.answer == "Stock is 2837 [S1]"
    assert result.stages["final"][0].workbook == "v2/Stock.xlsx"
    assert [r.row_start for r in result.prompt_sources] == [12]


async def test_pipeline_declines_without_prompt_sources_when_user_may_read_nothing() -> None:
    result = await _pipeline([_entry(["hr"])], [])("stock of bolt", User(groups=["finance"]))
    assert result.declined is True
    assert result.prompt_sources == []
