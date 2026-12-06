from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.core.errors import ModelLimitError
from excelrag.llm.base import LLMClient, LLMResult, Message
from excelrag.llm.size import estimate_tokens


class LimitedLLM:
    """A budget for one process: at most `max_calls` calls and `max_tokens` tokens in total.
    The check runs before the call (estimated size); real usage is added after it."""

    def __init__(self, inner: LLMClient, max_calls: int, max_tokens: int) -> None:
        self._inner, self._max_calls, self._max_tokens = inner, max_calls, max_tokens
        self.calls = 0
        self.tokens = 0

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        if self.calls >= self._max_calls:
            raise ModelLimitError(f"call limit reached ({self._max_calls})")
        if self.tokens + estimate_tokens(messages) > self._max_tokens:
            raise ModelLimitError(f"token limit reached ({self._max_tokens})")
        self.calls += 1
        result = await self._inner.complete(messages, schema)
        self.tokens += result.usage.input_tokens + result.usage.output_tokens
        return result
