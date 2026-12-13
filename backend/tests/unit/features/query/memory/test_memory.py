import json
from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.core.errors import LLMError
from excelrag.features.query.memory.rewrite import standalone_question
from excelrag.features.query.memory.turn import Thread, Turn
from excelrag.features.query.memory.window import MAX_TURNS, add_turn
from excelrag.llm.base import LLMResult, Message
from excelrag.llm.fake import FakeLLM

OWNER = "t1:alice"


def _thread(n: int, summary: str = "") -> Thread:
    turns = [Turn(question=f"q{i}", answer=f"a{i}") for i in range(n)]
    return Thread(owner=OWNER, summary=summary, turns=turns)


class _Broken:
    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        raise LLMError("down")


async def test_question_is_unchanged_when_thread_has_no_history() -> None:
    llm = FakeLLM([])  # a call would raise: none must happen
    assert await standalone_question(llm, "total GST?", _thread(0)) == "total GST?"


async def test_question_is_rewritten_when_thread_has_history() -> None:
    llm = FakeLLM([json.dumps({"question": "What is the total GST in April?"})])
    result = await standalone_question(llm, "and for April?", _thread(1))
    assert result == "What is the total GST in April?"


async def test_original_question_is_used_when_model_fails() -> None:
    assert await standalone_question(_Broken(), "and for April?", _thread(1)) == "and for April?"


async def test_original_question_is_used_when_reply_is_not_json() -> None:
    llm = FakeLLM(["sorry, no"])
    assert await standalone_question(llm, "and for April?", _thread(1)) == "and for April?"


async def test_turn_is_appended_when_under_the_limit() -> None:
    thread = await add_turn(FakeLLM([]), _thread(2), Turn(question="n", answer="m"))
    assert [t.question for t in thread.turns][-1] == "n"
    assert len(thread.turns) == 3


async def test_oldest_turns_become_summary_when_over_the_limit() -> None:
    llm = FakeLLM(["User asked about q0."])
    thread = await add_turn(llm, _thread(MAX_TURNS), Turn(question="new", answer="x"))
    assert len(thread.turns) == MAX_TURNS
    assert thread.turns[-1].question == "new"
    assert thread.turns[0].question == "q1"
    assert thread.summary == "User asked about q0."


async def test_old_summary_stays_when_summary_call_fails() -> None:
    thread = await add_turn(_Broken(), _thread(MAX_TURNS, "kept"), Turn(question="n", answer="m"))
    assert thread.summary == "kept"
    assert len(thread.turns) == MAX_TURNS
