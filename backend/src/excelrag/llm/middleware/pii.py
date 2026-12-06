from collections.abc import Sequence
from typing import Literal

import structlog
from pydantic import BaseModel

from excelrag.core.redact import find_pii, redact
from excelrag.llm.base import LLMClient, LLMResult, Message

log = structlog.get_logger()
PiiMode = Literal["off", "flag", "mask"]


class PiiLLM:
    """PII detection on what goes to the model. `flag`: log how many identifiers were sent (the
    default: answers need real GSTINs). `mask`: replace them before the call (for a model you
    do not trust with them). The rules are in `core/redact.py`."""

    def __init__(self, inner: LLMClient, mode: PiiMode = "flag") -> None:
        self._inner, self._mode = inner, mode

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        if self._mode == "off":
            return await self._inner.complete(messages, schema)
        found = find_pii("\n".join(m.content for m in messages))
        if found:
            log.info("pii_in_prompt", count=len(found), mode=self._mode)
        if self._mode == "mask" and found:
            messages = [m.model_copy(update={"content": redact(m.content)}) for m in messages]
        return await self._inner.complete(messages, schema)
