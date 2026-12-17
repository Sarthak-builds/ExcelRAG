from typing import Any, Literal

import structlog
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from excelrag.core.errors import GraphStateError, GuardrailError, LLMError, ReviewDeniedError
from excelrag.core.tracing import Tracing
from excelrag.features.query.generation import decline as reasons
from excelrag.features.query.generation.answer import Answer
from excelrag.features.query.generation.attempt import (
    MAX_ATTEMPTS,
    add_usage,
    answer_result,
    check_reply,
    finish,
    reply_text,
    retry_messages,
)
from excelrag.features.query.generation.prompt import build_prompt
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.orchestration.state import QueryState, Update
from excelrag.llm.base import LLMClient, LLMResult
from excelrag.llm.pricing import Pricing

log = structlog.get_logger()


def _reply_of(state: QueryState) -> LLMResult:
    if state.reply is None:  # `generate` sets it before `verify` and `retry` run
        raise GraphStateError("no model reply in the state")
    return state.reply


class AnswerNodes:
    """The nodes of `answer_graph`. Each calls our own functions and returns the state fields it
    changes. A node holds no rule of its own: the rules are in `generation/`."""

    def __init__(
        self,
        llm: LLMClient,
        *,
        model: str,
        pricing: Pricing | None,
        tracing: Tracing,
        decline_threshold: float | None,
    ) -> None:
        self._llm, self._model, self._pricing = llm, model, pricing
        self._tracing, self._threshold = tracing, decline_threshold

    def _decline(self, state: QueryState, reason: str) -> Update:
        return {"result": self._finish(state, reasons.decline(reason, state.sources))}

    def _finish(self, state: QueryState, result: AnswerResult) -> AnswerResult:
        """Add the tokens, the cost and the retry flag (one place for every way out)."""
        return finish(result, state.usage, state.attempts > 1, self._model, self._pricing)

    def gate(self, state: QueryState) -> Update:
        """Stop early when there is nothing to answer from. No model call is spent."""
        if not state.sources:
            return {"result": reasons.decline(reasons.NO_SOURCES)}
        if (
            self._threshold is not None
            and state.top_score is not None
            and state.top_score < self._threshold
        ):
            return {"result": reasons.decline(reasons.LOW_SCORE)}
        return {"messages": build_prompt(state.question, state.sources)}

    async def generate(self, state: QueryState) -> Update:
        with self._tracing.span("llm.generate", **{"gen_ai.request.model": self._model}) as span:
            try:
                reply = await self._llm.complete(state.messages, schema=Answer)
            except LLMError as error:  # graceful degradation: the rows are shown, not an error
                # Class names only: the message may hold request text, and prompts are private.
                cause = type(error.__cause__).__name__ if error.__cause__ else None
                log.warning("model_unavailable", error=type(error).__name__, cause=cause)
                return self._decline(state, reasons.MODEL_UNAVAILABLE)
            except (GuardrailError, ReviewDeniedError):
                return self._decline(state, reasons.BLOCKED)
            span.set_attribute("gen_ai.usage.input_tokens", reply.usage.input_tokens)
            span.set_attribute("gen_ai.usage.output_tokens", reply.usage.output_tokens)
        return {
            "reply": reply,
            "usage": add_usage(state.usage, reply.usage),
            "attempts": state.attempts + 1,
        }

    def verify(self, state: QueryState) -> Update:
        reply = _reply_of(state)
        with self._tracing.span("verify") as span:
            answer, failures = check_reply(reply, state.sources)
            span.set_attribute("excelrag.verified", answer is not None)
        if answer is None:
            return {"failures": failures}
        return {"result": self._finish(state, answer_result(answer, state.sources))}

    def retry(self, state: QueryState) -> Update:
        previous = reply_text(_reply_of(state))
        return {"messages": retry_messages(state.messages, previous, state.failures)}

    def give_up(self, state: QueryState) -> Update:
        return self._decline(state, reasons.VERIFICATION_FAILED)


def _after_gate(state: QueryState) -> Literal["generate", "__end__"]:
    return "__end__" if state.result is not None else "generate"


def _after_generate(state: QueryState) -> Literal["verify", "__end__"]:
    return "__end__" if state.result is not None else "verify"


def _after_verify(state: QueryState) -> Literal["retry", "give_up", "__end__"]:
    """The retry rule, in one place: one more attempt, then decline."""
    if state.result is not None:
        return "__end__"
    return "retry" if state.attempts < MAX_ATTEMPTS else "give_up"


def build_answer_graph(nodes: AnswerNodes) -> CompiledStateGraph[QueryState, Any, QueryState, Any]:
    graph = StateGraph(QueryState)
    graph.add_node("gate", nodes.gate)
    graph.add_node("generate", nodes.generate)
    graph.add_node("verify", nodes.verify)
    graph.add_node("retry", nodes.retry)
    graph.add_node("give_up", nodes.give_up)
    graph.add_edge(START, "gate")
    graph.add_conditional_edges("gate", _after_gate, {"generate": "generate", "__end__": END})
    graph.add_conditional_edges("generate", _after_generate, {"verify": "verify", "__end__": END})
    graph.add_conditional_edges(
        "verify", _after_verify, {"retry": "retry", "give_up": "give_up", "__end__": END}
    )
    graph.add_edge("retry", "generate")
    graph.add_edge("give_up", END)
    return graph.compile()
