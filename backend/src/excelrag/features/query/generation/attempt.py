import json

from excelrag.core.errors import InvalidAnswerError
from excelrag.features.query.generation.answer import Answer, parse_answer
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.generation.verify import verify
from excelrag.llm.base import LLMResult, Message, Usage
from excelrag.llm.pricing import Pricing

# One answer attempt, as plain functions (architecture §10.2). The graph in `orchestration/`
# decides when to run them and when to retry; the rules for one attempt live here.
MAX_ATTEMPTS = 2  # the first answer and one regeneration


def add_usage(total: Usage, more: Usage) -> Usage:
    return Usage(
        input_tokens=total.input_tokens + more.input_tokens,
        output_tokens=total.output_tokens + more.output_tokens,
    )


def check_reply(result: LLMResult, sources: list[PromptSource]) -> tuple[Answer | None, list[str]]:
    """(answer, no failures) when the reply is valid and grounded; else (None, the failures)."""
    try:
        answer = parse_answer(result)
    except InvalidAnswerError as error:
        return None, [f"the reply is not valid JSON for the answer format ({error})"]
    checked = verify(answer, sources)
    return (answer, []) if checked.ok else (None, checked.failures)


def reply_text(reply: LLMResult) -> str:
    return reply.text or json.dumps(reply.json_data, ensure_ascii=False)


def retry_messages(messages: list[Message], previous: str, failures: list[str]) -> list[Message]:
    """The prompt for the second attempt: the first reply and what was wrong with it."""
    complaint = (
        "Your answer failed the check: "
        + "; ".join(failures)
        + ". Answer again. Use only values that appear in the cited sources."
    )
    return [
        *messages,
        Message(role="assistant", content=previous),
        Message(role="user", content=complaint),
    ]


def finish(
    result: AnswerResult, usage: Usage, regenerated: bool, model: str, pricing: Pricing | None
) -> AnswerResult:
    cost = pricing.cost_usd(model, usage) if pricing else None
    return result.model_copy(update={"usage": usage, "regenerated": regenerated, "cost_usd": cost})


def answer_result(answer: Answer, sources: list[PromptSource]) -> AnswerResult:
    return AnswerResult(
        text=answer.answer,
        declined=answer.declined,
        decline_reason=answer.decline_reason,
        claims=answer.claims,
        sources=sources,
    )
