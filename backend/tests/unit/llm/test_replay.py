from pathlib import Path

import pytest

from excelrag.core.errors import ReplayMissError
from excelrag.llm.base import Message
from excelrag.llm.fake import FakeLLM
from excelrag.llm.replay import ReplayLLM

ASK = [Message(role="user", content="stock of bolt?")]


async def test_replay_returns_recorded_reply_when_prompt_is_the_same(tmp_path: Path) -> None:
    file = tmp_path / "replies.jsonl"
    live = ReplayLLM(file, "m", inner=FakeLLM(["2837"]))
    assert (await live.complete(ASK)).text == "2837"
    offline = ReplayLLM(file, "m")  # no inner model: it can only replay
    assert (await offline.complete(ASK)).text == "2837"


async def test_replay_raises_when_prompt_was_never_recorded(tmp_path: Path) -> None:
    offline = ReplayLLM(tmp_path / "none.jsonl", "m")
    with pytest.raises(ReplayMissError):
        await offline.complete(ASK)


async def test_replay_misses_when_the_prompt_changes_by_one_character(tmp_path: Path) -> None:
    file = tmp_path / "replies.jsonl"
    await ReplayLLM(file, "m", inner=FakeLLM(["a"])).complete(ASK)
    changed = [Message(role="user", content="stock of bolt??")]
    with pytest.raises(ReplayMissError):
        await ReplayLLM(file, "m").complete(changed)


async def test_replay_misses_when_the_model_changes(tmp_path: Path) -> None:
    file = tmp_path / "replies.jsonl"
    await ReplayLLM(file, "m1", inner=FakeLLM(["a"])).complete(ASK)
    with pytest.raises(ReplayMissError):
        await ReplayLLM(file, "m2").complete(ASK)


async def test_replay_keeps_json_answers_and_usage(tmp_path: Path) -> None:
    from excelrag.llm.base import LLMResult, Usage

    class Json:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            return LLMResult(json_data={"a": 1}, usage=Usage(input_tokens=5, output_tokens=2))

    file = tmp_path / "r.jsonl"
    await ReplayLLM(file, "m", inner=Json()).complete(ASK)
    again = await ReplayLLM(file, "m").complete(ASK)
    assert (again.json_data, again.usage.input_tokens) == ({"a": 1}, 5)
