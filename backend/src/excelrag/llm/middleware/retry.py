import asyncio
from collections.abc import Awaitable, Callable, Sequence

from pydantic import BaseModel

from excelrag.core.errors import LLMError, ModelLimitError
from excelrag.llm.base import LLMClient, LLMResult, Message

Sleep = Callable[[float], Awaitable[None]]


class RetryingLLM:
    """Retry a failed call with exponential backoff (delay, 2x delay, 4x delay ...).
    A spent budget is not retried: waiting does not give more budget."""

    def __init__(
        self,
        inner: LLMClient,
        attempts: int = 3,
        base_delay: float = 0.5,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._inner, self._attempts, self._delay, self._sleep = inner, attempts, base_delay, sleep

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        for attempt in range(self._attempts):
            try:
                return await self._inner.complete(messages, schema)
            except ModelLimitError:
                raise
            except LLMError:
                if attempt == self._attempts - 1:
                    raise
                await self._sleep(self._delay * 2**attempt)
        raise LLMError("no attempt was made")  # attempts < 1
