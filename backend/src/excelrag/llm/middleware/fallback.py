from collections.abc import Sequence

import structlog
from pydantic import BaseModel

from excelrag.core.errors import LLMError
from excelrag.llm.base import LLMClient, LLMResult, Message

log = structlog.get_logger()


class FallbackLLM:
    """Use the backup model when the main model fails."""

    def __init__(self, primary: LLMClient, backup: LLMClient) -> None:
        self._primary, self._backup = primary, backup

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        try:
            return await self._primary.complete(messages, schema)
        except LLMError as error:
            log.warning("llm_fallback", reason=str(error))
            return await self._backup.complete(messages, schema)
