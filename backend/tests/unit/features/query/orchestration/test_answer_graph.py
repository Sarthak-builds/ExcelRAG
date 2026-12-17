import json
from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.core.tracing import Tracing
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.orchestration.answer_graph import AnswerNodes, build_answer_graph
from excelrag.features.query.orchestration.state import QueryState
from excelrag.llm.base import LLMResult, Message
from excelrag.llm.fake import FakeLLM

SOURCE = PromptSource(
    label="S1", workbook_name="Stock.xlsx", sheet="Stock", row_start=12, row_end=12,
    text="Row 12: Item: Bolt | Stock: 2837",
)  # fmt: skip


def _reply(value: str) -> str:
    claim = {"text": "stock", "sources": ["S1"], "values": [value]}
    return json.dumps({"answer": f"Stock is {value} [S1]", "claims": [claim],
                       "declined": False, "decline_reason": None})  # fmt: skip


class Spy(FakeLLM):
    def __init__(self, replies: Sequence[str]) -> None:
        super().__init__(replies)
        self.prompts: list[list[Message]] = []

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        self.prompts.append(list(messages))
        return await super().complete(messages, schema)


async def _run(llm: FakeLLM, sources: list[PromptSource], top: float | None = 1.0,
               threshold: float | None = None) -> QueryState:  # fmt: skip
    nodes = AnswerNodes(
        llm, model="m", pricing=None, tracing=Tracing(), decline_threshold=threshold
    )
    graph = build_answer_graph(nodes)
    state = QueryState(question="stock of bolt", sources=sources, top_score=top)
    return QueryState.model_validate(await graph.ainvoke(state))


async def test_retry_prompt_carries_the_failures_when_the_first_answer_is_wrong() -> None:
    llm = Spy([_reply("9999"), _reply("2837")])
    final = await _run(llm, [SOURCE])
    assert final.result is not None
    assert not final.result.declined
    assert final.result.regenerated is True
    assert "failed the check" in llm.prompts[1][-1].content
    assert final.attempts == 2


async def test_graph_stops_after_two_attempts() -> None:
    final = await _run(Spy([_reply("1"), _reply("2")]), [SOURCE])
    assert final.result is not None
    assert final.result.decline_reason == "verification_failed"
    assert final.attempts == 2


async def test_graph_spends_no_model_call_when_there_are_no_sources() -> None:
    final = await _run(Spy([]), [])  # an empty script: any call would raise
    assert final.result is not None
    assert final.result.decline_reason == "no_sources"
    assert final.attempts == 0


async def test_graph_declines_low_score_before_the_model_call() -> None:
    final = await _run(Spy([]), [SOURCE], top=0.1, threshold=0.5)
    assert final.result is not None
    assert final.result.decline_reason == "low_score"


async def test_graph_ends_with_the_answer_when_the_verifier_passes() -> None:
    final = await _run(Spy([_reply("2837")]), [SOURCE])
    assert final.result is not None
    assert (final.result.declined, final.result.regenerated, final.attempts) == (False, False, 1)


async def test_graph_declines_model_unavailable_when_the_model_fails() -> None:
    from excelrag.core.errors import LLMError

    class Down:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            raise LLMError("down")

    final = await _run(Down(), [SOURCE])  # type: ignore[arg-type]
    assert final.result is not None
    assert final.result.decline_reason == "model_unavailable"
    assert [s.label for s in final.result.sources] == ["S1"]


async def test_graph_declines_blocked_when_a_guardrail_stops_the_call() -> None:
    from excelrag.core.errors import GuardrailError

    class Blocked:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            raise GuardrailError("no")

    final = await _run(Blocked(), [SOURCE])  # type: ignore[arg-type]
    assert final.result is not None
    assert final.result.decline_reason == "blocked"


async def test_model_failure_is_logged_with_its_error_class_when_the_model_fails() -> None:
    from structlog.testing import capture_logs

    from excelrag.core.errors import LLMError

    class Down:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            raise LLMError("down") from TimeoutError()

    with capture_logs() as logs:
        await _run(Down(), [SOURCE])  # type: ignore[arg-type]
    (entry,) = [e for e in logs if e["event"] == "model_unavailable"]
    # Class names only: the message may hold request text, and prompts are private.
    assert (entry["error"], entry["cause"]) == ("LLMError", "TimeoutError")
