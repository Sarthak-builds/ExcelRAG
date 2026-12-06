from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel

from excelrag.core.errors import ReviewDeniedError
from excelrag.core.redact import find_pii
from excelrag.llm.base import LLMClient, LLMResult, Message


class ReviewGate(Protocol):
    """Where a human decides. A real gate (a queue, a chat message) plugs in here."""

    async def approve(self, reason: str) -> bool: ...


class DenyAllGate:
    """The safe default: no human is connected, so a high-risk call does not run."""

    async def approve(self, reason: str) -> bool:
        return False


class AutoApproveGate:
    """For tests and local demos only."""

    async def approve(self, reason: str) -> bool:
        return True


class ReviewedLLM:
    """Human in the loop. A call is high risk when the prompt carries many personal identifiers
    at once (bulk personal data). High-risk calls wait for the gate. The app has no tool with side
    effects (CLAUDE.md §10), so this is the one place a person can stop a call."""

    def __init__(self, inner: LLMClient, gate: ReviewGate, max_pii: int = 20) -> None:
        self._inner, self._gate, self._max_pii = inner, gate, max_pii

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        count = len(find_pii("\n".join(m.content for m in messages)))
        if count > self._max_pii and not await self._gate.approve(f"{count} personal identifiers"):
            raise ReviewDeniedError(f"a person did not approve a prompt with {count} identifiers")
        return await self._inner.complete(messages, schema)
