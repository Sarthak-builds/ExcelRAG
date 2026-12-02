from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.core.errors import FakeScriptExhaustedError
from excelrag.llm.base import LLMResult, Message


class FakeLLM:
    """Returns the scripted replies in order, so a test controls what the model says."""

    def __init__(self, replies: Sequence[str]) -> None:
        self._replies = iter(replies)

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        try:
            return LLMResult(text=next(self._replies))
        except StopIteration:
            raise FakeScriptExhaustedError("FakeLLM has no scripted reply left") from None
