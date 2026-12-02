import pytest

from excelrag.core.errors import FakeScriptExhaustedError
from excelrag.llm.base import Message
from excelrag.llm.fake import FakeLLM


async def test_fake_llm_returns_scripted_replies_in_order() -> None:
    llm = FakeLLM(replies=["first", "second"])
    question = [Message(role="user", content="Which customer has INV/24-25/0412?")]

    first = await llm.complete(question)
    second = await llm.complete(question)

    assert [first.text, second.text] == ["first", "second"]


async def test_fake_llm_raises_when_script_is_exhausted() -> None:
    llm = FakeLLM(replies=["only"])
    question = [Message(role="user", content="Total sales in FY 2024-25?")]
    await llm.complete(question)

    with pytest.raises(FakeScriptExhaustedError):
        await llm.complete(question)
