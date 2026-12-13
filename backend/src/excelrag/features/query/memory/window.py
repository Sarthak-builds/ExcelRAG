import structlog

from excelrag.core.errors import LLMError
from excelrag.features.query.memory.turn import Thread, Turn
from excelrag.llm.base import LLMClient, Message

log = structlog.get_logger()

# The prompt of a follow-up carries at most this many turns. Older ones become the summary.
MAX_TURNS = 6

_PROMPT = """You keep the memory of a conversation about spreadsheets short.
Merge the OLD SUMMARY and the TURNS into one new summary of at most 120 words.
Keep: the workbook, sheet, month, party and code names the user cares about, and what was decided.
Do not copy long numbers tables. Return the summary text only."""


async def add_turn(llm: LLMClient, thread: Thread, turn: Turn) -> Thread:
    """Append the turn. Over the limit, the oldest turns are folded into the summary.
    If the summary call fails, the turns are still dropped and the old summary stays: the
    conversation goes on with less memory, never with an error."""
    turns = [*thread.turns, turn]
    if len(turns) <= MAX_TURNS:
        return thread.model_copy(update={"turns": turns})
    old, recent = turns[:-MAX_TURNS], turns[-MAX_TURNS:]
    summary = await _summarise(llm, thread.summary, old)
    return thread.model_copy(update={"summary": summary, "turns": recent})


async def _summarise(llm: LLMClient, summary: str, old: list[Turn]) -> str:
    text = "\n".join(f"Q: {t.question}\nA: {t.answer}" for t in old)
    content = f"OLD SUMMARY\n{summary or '(none)'}\n\nTURNS\n{text}"
    try:
        reply = await llm.complete(
            [Message(role="system", content=_PROMPT), Message(role="user", content=content)]
        )
    except LLMError as error:
        log.warning("summary_failed", error=type(error).__name__)
        return summary
    return (reply.text or "").strip() or summary
