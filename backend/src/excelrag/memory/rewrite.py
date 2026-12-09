import json

import structlog
from pydantic import BaseModel, ValidationError

from excelrag.core.errors import LLMError
from excelrag.llm.base import LLMClient, Message
from excelrag.memory.turn import Thread

log = structlog.get_logger()

_PROMPT = """You rewrite a follow-up question so it can be understood alone.
You get a SUMMARY and the recent TURNS of a conversation about spreadsheets, then the NEW question.
Rules:
- Return {"question": "..."} and nothing else.
- Fill in what the new question leaves out (the sheet, the month, the party) from the conversation.
- Keep every code (invoice number, GSTIN, SKU) exactly as written.
- Keep the language of the question.
- If the new question is already complete, return it unchanged.
- Do not answer it. Do not add facts that are not in the conversation."""


class _Standalone(BaseModel):
    question: str


async def standalone_question(llm: LLMClient, question: str, thread: Thread) -> str:
    """A complete question for the search and the SQL tool. With no history, it is the question
    as it is. If the model fails, the original question is used (memory is best effort)."""
    if not thread.turns and not thread.summary:
        return question
    history = "\n".join(f"Q: {t.question}\nA: {t.answer}" for t in thread.turns)
    prompt = f"SUMMARY\n{thread.summary or '(none)'}\n\nTURNS\n{history}\n\nNEW\n{question}"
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
