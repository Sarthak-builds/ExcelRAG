import json

from excelrag.core.errors import (
    GuardrailError,
    InvalidAnswerError,
    LLMError,
    ReviewDeniedError,
)
from excelrag.core.tracing import Tracing
from excelrag.generation import decline as reasons
from excelrag.generation.answer import Answer, parse_answer
from excelrag.generation.prompt import PromptSource, build_prompt, to_sources
from excelrag.generation.result import AnswerResult
from excelrag.generation.verify import verify
from excelrag.llm.base import LLMClient, LLMResult, Message, Usage
from excelrag.llm.pricing import Pricing
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.retriever import FINAL_STAGE, RetrievalResult, Retriever

_MAX_ATTEMPTS = 2  # the first answer and one regeneration (architecture §10.2)


def _add(total: Usage, more: Usage) -> Usage:
    return Usage(
        input_tokens=total.input_tokens + more.input_tokens,
        output_tokens=total.output_tokens + more.output_tokens,
    )


def _retry_message(failures: list[str]) -> Message:
    return Message(
        role="user",
        content=(
            "Your answer failed the check: "
            + "; ".join(failures)
            + ". Answer again. Use only values that appear in the cited sources."
        ),
    )


class AnswerService:
    """Question in, cited answer out. Retrieval, prompt, model, verifier, decline."""

    def __init__(
        self,
        retriever: Retriever,
        llm: LLMClient,
        *,
        model: str = "",
        pricing: Pricing | None = None,
        tracing: Tracing | None = None,
        decline_threshold: float | None = None,
    ) -> None:
        self._retriever = retriever
        self._llm = llm
        self._model = model
        self._pricing = pricing
        self._tracing = tracing or Tracing()
        self._threshold = decline_threshold

    async def answer(self, question: str, user: SearchFilter) -> AnswerResult:
        return await self.answer_from(question, await self._retriever.search(question, user))

    async def answer_from(self, question: str, found: RetrievalResult) -> AnswerResult:
        """Answer from a search that was already done (the eval keeps the stages of the search)."""
        final = found.stages[FINAL_STAGE]
        if self._threshold is not None and final and final[0].score < self._threshold:
            return reasons.decline(reasons.LOW_SCORE)  # weak evidence: no model call
        return await self.answer_from_sources(question, to_sources(final))

    async def answer_from_sources(
        self, question: str, sources: list[PromptSource], extra_usage: Usage | None = None
    ) -> AnswerResult:
        """Answer from sources chosen by the caller (row-groups, a SQL result, or both)."""
        if not sources:
            return reasons.decline(reasons.NO_SOURCES)  # no model call: nothing to ground on
        messages = build_prompt(question, sources)
        usage = extra_usage or Usage()  # tokens already spent (for example on the SQL)
        failures: list[str] = []
        for attempt in range(_MAX_ATTEMPTS):
            with self._tracing.span(
                "llm.generate", **{"gen_ai.request.model": self._model}
            ) as span:
                try:
                    result = await self._llm.complete(messages, schema=Answer)
                except LLMError:  # graceful degradation: show the matched rows, not an error
                    return self._finish(
                        reasons.decline(reasons.MODEL_UNAVAILABLE, sources), usage, False
                    )
                except (GuardrailError, ReviewDeniedError):
                    return self._finish(reasons.decline(reasons.BLOCKED, sources), usage, False)
                span.set_attribute("gen_ai.usage.input_tokens", result.usage.input_tokens)
                span.set_attribute("gen_ai.usage.output_tokens", result.usage.output_tokens)
            usage = _add(usage, result.usage)
            with self._tracing.span("verify") as verify_span:
                answer, failures = self._check(result, sources)
                verify_span.set_attribute("excelrag.verified", answer is not None)
            if answer is not None:
                return self._result(answer, sources, usage, regenerated=attempt > 0)
            previous = result.text or json.dumps(result.json_data, ensure_ascii=False)
            messages = [
                *messages,
                Message(role="assistant", content=previous),
                _retry_message(failures),
            ]
        return self._finish(reasons.decline(reasons.VERIFICATION_FAILED, sources), usage, True)

    @staticmethod
    def _check(result: LLMResult, sources: list[PromptSource]) -> tuple[Answer | None, list[str]]:
        try:
            answer = parse_answer(result)
        except InvalidAnswerError as error:
            return None, [f"the reply is not valid JSON for the answer format ({error})"]
        checked = verify(answer, sources)
        return (answer, []) if checked.ok else (None, checked.failures)

    def _result(
        self, answer: Answer, sources: list[PromptSource], usage: Usage, *, regenerated: bool
    ) -> AnswerResult:
        return self._finish(
            AnswerResult(
                text=answer.answer,
                declined=answer.declined,
                decline_reason=answer.decline_reason,
                claims=answer.claims,
                sources=sources,
            ),
            usage,
            regenerated,
        )

    def _finish(self, result: AnswerResult, usage: Usage, regenerated: bool) -> AnswerResult:
        cost = self._pricing.cost_usd(self._model, usage) if self._pricing else None
        return result.model_copy(
            update={"usage": usage, "regenerated": regenerated, "cost_usd": cost}
        )
