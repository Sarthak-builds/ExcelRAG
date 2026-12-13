import json

from excelrag.access.rule import SearchFilter
from excelrag.embedding.embedder import FakeEmbedder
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
USER = SearchFilter(tenant_id="acme", groups=["finance"])
TEXT = "Row 12: Item: Bolt | Stock: 2837"


def _entry(access: list[str] | None = None, text: str = TEXT) -> FakeEntry:
    hit = Hit(chunk_id="c1", workbook_id="w", workbook_name="Stock.xlsx", sheet="Stock",
              row_start=12, row_end=12, text=text, version=2, score=0.0)  # fmt: skip
    return FakeEntry(hit=hit, vector=EMBEDDER.embed([text])[0], tenant_id="acme",
                     access_groups=access or ["finance"], is_current=True)  # fmt: skip


def _service(llm: FakeLLM, entries: list[FakeEntry] | None = None) -> AnswerService:
    found = entries if entries is not None else [_entry()]
    retriever = Retriever(EMBEDDER, FakeVectorIndex(found), FakeKeywordIndex(found))
    return AnswerService(retriever, llm)


def _reply(value: str, source: str = "S1") -> str:
    claim = {"text": "stock", "sources": [source], "values": [value]}
    return json.dumps({"answer": f"Stock is {value} [{source}]", "claims": [claim],
                       "declined": False, "decline_reason": None})  # fmt: skip


async def test_answer_returns_cited_answer_when_verifier_passes() -> None:
    result = await _service(FakeLLM([_reply("2837")])).answer("stock of bolt", USER)
    assert (result.declined, result.regenerated) == (False, False)
    assert result.text == "Stock is 2837 [S1]"
    assert [s.label for s in result.sources] == ["S1"]


async def test_answer_regenerates_once_when_verifier_fails_then_passes() -> None:
    result = await _service(FakeLLM([_reply("9999"), _reply("2837")])).answer("stock", USER)
    assert (result.declined, result.regenerated) == (False, True)


async def test_answer_declines_when_verifier_fails_twice() -> None:
    result = await _service(FakeLLM([_reply("9999"), _reply("8888")])).answer("stock", USER)
    assert result.declined is True
    assert result.decline_reason == "verification_failed"


async def test_answer_declines_without_calling_the_model_when_nothing_was_found() -> None:
    llm = FakeLLM([])  # any call would raise: the script is empty
    result = await _service(llm, entries=[]).answer("stock", USER)
    assert (result.declined, result.decline_reason) == (True, "no_sources")


async def test_answer_passes_the_model_decline_through() -> None:
    reply = json.dumps(
        {"answer": "", "claims": [], "declined": True, "decline_reason": "not in data"}
    )
    result = await _service(FakeLLM([reply])).answer("profit margin", USER)
    assert (result.declined, result.decline_reason) == (True, "not in data")


async def test_answer_regenerates_when_reply_is_not_json() -> None:
    result = await _service(FakeLLM(["sorry", _reply("2837")])).answer("stock", USER)
    assert (result.declined, result.regenerated) == (False, True)


async def test_prompt_never_holds_a_row_group_the_user_may_not_read() -> None:
    class Recording(FakeLLM):
        def __init__(self) -> None:
            super().__init__(
                [json.dumps({"answer": "", "claims": [], "declined": True, "decline_reason": "x"})]
            )
            self.prompts: list[str] = []

        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            self.prompts += [m.content for m in messages]
            return await super().complete(messages, schema)

    llm = Recording()
    secret = _entry(access=["hr"], text="Row 5: Employee: Ramesh | Salary: 54341.70")
    await _service(llm, [secret, _entry()]).answer("salary of Ramesh stock", USER)
    assert all("54341.70" not in prompt for prompt in llm.prompts)


async def test_answer_from_uses_the_given_search_without_searching_again() -> None:
    service = _service(FakeLLM([_reply("2837")]))
    found = await service._retriever.search("stock of bolt", USER)
    result = await service.answer_from("stock of bolt", found)
    assert result.text == "Stock is 2837 [S1]"


async def test_answer_declines_when_best_score_is_below_threshold() -> None:
    entries = [_entry()]
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    service = AnswerService(retriever, FakeLLM([]), decline_threshold=99.0)  # no reply scripted
    result = await service.answer("stock of bolt", USER)
    assert (result.declined, result.decline_reason) == (True, "low_score")


async def test_answer_degrades_to_a_decline_with_sources_when_the_model_fails() -> None:
    from excelrag.core.errors import LLMError

    class Down:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            raise LLMError("down")

    result = await _service(Down()).answer("stock of bolt", USER)  # type: ignore[arg-type]
    assert (result.declined, result.decline_reason) == (
        "model_unavailable" != None,
        "model_unavailable",
    )
    assert [s.label for s in result.sources] == ["S1"]
