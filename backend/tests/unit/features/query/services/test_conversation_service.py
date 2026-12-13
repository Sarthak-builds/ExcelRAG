import json

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import ThreadNotFoundError
from excelrag.core.security import Identity
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.orchestration.preferences import PreferenceStore
from excelrag.features.query.orchestration.thread import ThreadMemory
from excelrag.features.query.routing.router import RouteDecision
from excelrag.features.query.services.conversation_service import ConversationService
from excelrag.features.query.services.query_service import QueryOutcome
from excelrag.llm.fake import FakeLLM

ALICE = Identity(user_id="alice", tenant_id="t1", groups=["finance"])
BOB = Identity(user_id="bob", tenant_id="t1", groups=["finance"])
RESTRICTED_ROW = "Row 3 | GSTIN 27AAPFU0939F1ZV | restricted payroll cell"


class _Answers:
    """Records the question it gets and answers with one row-group source."""

    def __init__(self) -> None:
        self.questions: list[str] = []
        self.users: list[SearchFilter] = []

    async def answer(self, question: str, user: SearchFilter) -> QueryOutcome:
        self.questions.append(question)
        self.users.append(user)
        source = PromptSource(
            label="S1", workbook_name="gst.xlsx", sheet="Sales", row_start=3, row_end=5,
            text=RESTRICTED_ROW,
        )  # fmt: skip
        result = AnswerResult(
            text=f"answer {len(self.questions)} [S1]", declined=False, sources=[source]
        )
        return QueryOutcome(result=result, route=RouteDecision(route="LOOKUP", confidence=1))


def _service(replies: list[str]) -> tuple[ConversationService, _Answers, ThreadMemory]:
    answers, memory = _Answers(), ThreadMemory(InMemorySaver())
    service = ConversationService(
        answers, memory, PreferenceStore(InMemoryStore()), FakeLLM(replies)
    )
    return service, answers, memory


async def test_new_thread_is_made_when_no_thread_id_is_given() -> None:
    service, _, _ = _service([])
    first = await service.ask("total GST?", ALICE)
    assert first.thread_id


async def test_follow_up_is_answered_with_rewritten_question_when_thread_has_history() -> None:
    rewrite = json.dumps({"question": "What is the total GST in April?"})
    service, answers, _ = _service([rewrite])
    first = await service.ask("total GST in March?", ALICE)
    await service.ask("and for April?", ALICE, first.thread_id)
    assert answers.questions == ["total GST in March?", "What is the total GST in April?"]


async def test_memory_keeps_original_question_and_citation_place_only() -> None:
    service, _, memory = _service([json.dumps({"question": "x"})])
    first = await service.ask("total GST in March?", ALICE)
    thread = await memory.load(first.thread_id, "t1:alice")
    assert thread.turns[0].question == "total GST in March?"
    assert thread.turns[0].citations == ["S1 · gst.xlsx › Sales rows 3–5"]
    assert RESTRICTED_ROW not in thread.model_dump_json()


async def test_user_groups_come_from_identity_when_asking_in_a_thread() -> None:
    service, answers, _ = _service([])
    await service.ask("q", ALICE)
    assert answers.users[0].groups == ["finance"]
    assert answers.users[0].tenant_id == "t1"


async def test_ask_fails_when_thread_belongs_to_another_user() -> None:
    service, answers, _ = _service([])
    first = await service.ask("q", ALICE)
    with pytest.raises(ThreadNotFoundError):
        await service.ask("q2", BOB, first.thread_id)
    assert len(answers.questions) == 1  # nothing was searched for Bob


async def test_forget_removes_thread_when_owner_asks() -> None:
    service, _, _ = _service([])
    first = await service.ask("q", ALICE)
    await service.forget(first.thread_id, ALICE)
    with pytest.raises(ThreadNotFoundError):
        await service.ask("q", ALICE, first.thread_id)


async def test_saved_preference_reaches_the_rewrite_when_thread_is_new() -> None:
    seen: list[str] = []

    class _Spy(FakeLLM):
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            seen.append(messages[-1].content)
            return await super().complete(messages, schema)

    answers, memory = _Answers(), ThreadMemory(InMemorySaver())
    likes = PreferenceStore(InMemoryStore())
    await likes.add("t1", "alice", "My financial year starts in April")
    llm = _Spy([json.dumps({"question": "total sales for FY from April"})])
    await ConversationService(answers, memory, likes, llm).ask("total sales this year?", ALICE)
    assert "financial year starts in April" in seen[0]
    assert answers.questions == ["total sales for FY from April"]
