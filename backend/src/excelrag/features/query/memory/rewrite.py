import json
from collections.abc import Sequence

import structlog
from pydantic import BaseModel, ValidationError

from excelrag.core.errors import LLMError
from excelrag.features.query.memory.turn import Thread
from excelrag.llm.base import LLMClient, Message

log = structlog.get_logger()

_PROMPT = """You rewrite a follow-up question so it can be understood alone.
You get the user's PREFERENCES, a SUMMARY and the recent TURNS of a conversation about
spreadsheets, then the NEW question.
Rules:
- Return {"question": "..."} and nothing else.
- Fill in what the new question leaves out (the sheet, the month, the party) from the conversation.
- Apply a preference only when the question needs it (for example the start of the financial year).
- Keep every code (invoice number, GSTIN, SKU) exactly as written.
- Keep the language of the question.
- If the new question is already complete, return it unchanged.
- Do not answer it. Do not add facts that are not in the conversation."""


class _Standalone(BaseModel):
    question: str


async def standalone_question(
    llm: LLMClient, question: str, thread: Thread, preferences: Sequence[str] = ()
) -> str:
    """A complete question for the search and the SQL tool. With no history, it is the question
    as it is. If the model fails, the original question is used (memory is best effort)."""
    if not thread.turns and not thread.summary and not preferences:
        return question
    history = "\n".join(f"Q: {t.question}\nA: {t.answer}" for t in thread.turns)
    likes = "\n".join(f"- {p}" for p in preferences) or "(none)"
    prompt = (
        f"PREFERENCES\n{likes}\n\nSUMMARY\n{thread.summary or '(none)'}\n\n"
        f"TURNS\n{history}\n\nNEW\n{question}"
    )
    try:
        reply = await llm.complete(
            [Message(role="system", content=_PROMPT), Message(role="user", content=prompt)],
            schema=_Standalone,
        )
        data = reply.json_data if reply.json_data is not None else json.loads(reply.text or "")
        rewritten = _Standalone.model_validate(data).question.strip()
    except (LLMError, json.JSONDecodeError, ValidationError, TypeError) as error:
        log.warning("rewrite_failed", error=type(error).__name__)
        return question
    return rewritten or question
