from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.llm.base import LLMClient, LLMResult, Message
from excelrag.llm.size import estimate_tokens

_ASK = "Summarise this conversation in under 150 words. Keep every number and code exactly."


class SummarisingLLM:
    """Keep long conversations inside the context window. When the estimate is over the limit,
    the middle turns are replaced by one summary (made by `summariser`). The first message
    (the system rules or the first question) and the last message always stay."""

    def __init__(self, inner: LLMClient, summariser: LLMClient, max_tokens: int) -> None:
        self._inner, self._summariser, self._max_tokens = inner, summariser, max_tokens

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        if estimate_tokens(messages) <= self._max_tokens or len(messages) < 4:
            return await self._inner.complete(messages, schema)
        middle = messages[1:-1]
        transcript = "\n".join(f"{m.role}: {m.content}" for m in middle)
        summary = await self._summariser.complete(
            [Message(role="user", content=f"{_ASK}\n\n{transcript}")]
        )
        note = Message(role="user", content=f"Summary of the earlier turns: {summary.text or ''}")
        return await self._inner.complete([messages[0], note, messages[-1]], schema)
