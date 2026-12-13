from typing import Protocol

from pydantic import BaseModel

from excelrag.access.rule import SearchFilter
from excelrag.core.security import Identity
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.memory.rewrite import standalone_question
from excelrag.features.query.memory.turn import Turn
from excelrag.features.query.memory.window import add_turn
from excelrag.features.query.orchestration.preferences import PreferenceStore
from excelrag.features.query.orchestration.thread import ThreadMemory
from excelrag.features.query.services.query_service import QueryOutcome
from excelrag.llm.base import LLMClient


class Answerer(Protocol):
    async def answer(self, question: str, user: SearchFilter) -> QueryOutcome: ...


class ConversationOutcome(BaseModel):
    thread_id: str
    outcome: QueryOutcome


class ConversationService:
    """A question inside a thread: read the memory, make the question stand alone, answer it with
    the query graph, then write the turn back. Memory is best effort: it never blocks an answer
    (`standalone_question` and `add_turn` fall back when the model fails)."""

    def __init__(
        self,
        answers: Answerer,
        memory: ThreadMemory,
        preferences: PreferenceStore,
        llm: LLMClient,
    ) -> None:
        self._answers, self._memory, self._preferences, self._llm = (
            answers,
            memory,
            preferences,
            llm,
        )

    async def ask(
        self, question: str, identity: Identity, thread_id: str | None = None
    ) -> ConversationOutcome:
        owner = owner_of(identity)
        thread_id = thread_id or await self._memory.create(owner)
        thread = await self._memory.load(thread_id, owner)  # 404 for a foreign thread
        user = SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups)
        saved = await self._preferences.list(identity.tenant_id, identity.user_id)
        standalone = await standalone_question(self._llm, question, thread, [p.text for p in saved])
        outcome = await self._answers.answer(standalone, user)
        turn = Turn(
            question=question,
            answer=outcome.result.text,
            citations=[] if outcome.result.declined else _citations(outcome.result.sources),
            declined=outcome.result.declined,
        )
        thread = await add_turn(self._llm, thread, turn)
        await self._memory.save(thread_id, owner, thread.summary, thread.turns)
        return ConversationOutcome(thread_id=thread_id, outcome=outcome)

    async def forget(self, thread_id: str, identity: Identity) -> None:
        await self._memory.delete(thread_id, owner_of(identity))


def owner_of(identity: Identity) -> str:
    return f"{identity.tenant_id}:{identity.user_id}"


def _citations(sources: list[PromptSource]) -> list[str]:
    """Labels and places only. The row text is not kept (it may be restricted)."""
    return [
        f"{s.label} · SQL on {s.sheet}"
        if s.kind == "sql"
        else f"{s.label} · {s.workbook_name} › {s.sheet} rows {s.row_start}–{s.row_end}"
        for s in sources
    ]
