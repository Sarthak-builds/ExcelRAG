from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.core.errors import GuardrailError
from excelrag.llm.base import LLMClient, LLMResult, Message


class GuardedLLM:
    """Cheap checks before and after the call. They do not replace the verifier (generation/
    verify.py checks the facts); they stop obviously bad calls early.
    Input: not empty, not longer than `max_chars`. Output: not empty."""

    def __init__(self, inner: LLMClient, max_chars: int = 200_000) -> None:
        self._inner, self._max_chars = inner, max_chars

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        size = sum(len(m.content) for m in messages)
        if size == 0:
            raise GuardrailError("the prompt is empty")
        if size > self._max_chars:
            raise GuardrailError(
                f"the prompt has {size} characters; the limit is {self._max_chars}"
            )
        result = await self._inner.complete(messages, schema)
        if not (result.text or result.json_data):
            raise GuardrailError("the model gave an empty reply")
        return result
