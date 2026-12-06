from collections.abc import Sequence

import pytest
from pydantic import BaseModel

from excelrag.core.errors import GuardrailError, LLMError, ModelLimitError, ReviewDeniedError
from excelrag.llm.base import LLMResult, Message, Usage
from excelrag.llm.fake import FakeLLM
from excelrag.llm.middleware.fallback import FallbackLLM
from excelrag.llm.middleware.guardrails import GuardedLLM
from excelrag.llm.middleware.limit import LimitedLLM
from excelrag.llm.middleware.pii import PiiLLM
from excelrag.llm.middleware.retry import RetryingLLM
from excelrag.llm.middleware.review import AutoApproveGate, DenyAllGate, ReviewedLLM
from excelrag.llm.middleware.stack import build_llm_stack
from excelrag.llm.middleware.summarise import SummarisingLLM

HELLO = [Message(role="user", content="hello")]
GSTIN = "29ABCDE1234F1Z5"


class Flaky:
    """Fails `failures` times, then answers. Records what it was asked."""

    def __init__(self, failures: int, reply: str = "ok") -> None:
        self.failures, self.reply, self.seen = failures, reply, []  # type: ignore[var-annotated]

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        self.seen.append(list(messages))
        if self.failures > 0:
            self.failures -= 1
            raise LLMError("boom")
        return LLMResult(text=self.reply, usage=Usage(input_tokens=5, output_tokens=5))


async def test_retry_waits_longer_each_time_then_succeeds() -> None:
    delays: list[float] = []

    async def sleep(seconds: float) -> None:
        delays.append(seconds)

    result = await RetryingLLM(Flaky(2), attempts=3, base_delay=1.0, sleep=sleep).complete(HELLO)
    assert (result.text, delays) == ("ok", [1.0, 2.0])


async def test_retry_raises_after_the_last_attempt() -> None:
    async def sleep(seconds: float) -> None: ...

    with pytest.raises(LLMError):
        await RetryingLLM(Flaky(5), attempts=2, sleep=sleep).complete(HELLO)


async def test_retry_does_not_retry_a_spent_budget() -> None:
    inner = LimitedLLM(Flaky(0), max_calls=0, max_tokens=10)
    with pytest.raises(ModelLimitError):
        await RetryingLLM(inner, attempts=3).complete(HELLO)


async def test_fallback_uses_the_backup_when_the_main_model_fails() -> None:
    result = await FallbackLLM(Flaky(9), Flaky(0, "backup")).complete(HELLO)
    assert result.text == "backup"


async def test_limit_stops_the_call_after_the_budget_is_used() -> None:
    limited = LimitedLLM(Flaky(0), max_calls=1, max_tokens=1000)
    await limited.complete(HELLO)
    with pytest.raises(ModelLimitError):
        await limited.complete(HELLO)


async def test_pii_mask_hides_identifiers_from_the_model() -> None:
    inner = Flaky(0)
    await PiiLLM(inner, "mask").complete([Message(role="user", content=f"GSTIN {GSTIN}")])
    assert inner.seen[0][0].content == "GSTIN [GSTIN]"


async def test_pii_flag_sends_text_unchanged() -> None:
    inner = Flaky(0)
    await PiiLLM(inner, "flag").complete([Message(role="user", content=f"GSTIN {GSTIN}")])
    assert GSTIN in inner.seen[0][0].content


async def test_review_blocks_bulk_personal_data_without_approval() -> None:
    bulk = [Message(role="user", content=" ".join([GSTIN] * 3))]
    with pytest.raises(ReviewDeniedError):
        await ReviewedLLM(Flaky(0), DenyAllGate(), max_pii=2).complete(bulk)
    assert (await ReviewedLLM(Flaky(0), AutoApproveGate(), max_pii=2).complete(bulk)).text == "ok"


async def test_summarise_replaces_the_middle_turns_when_the_prompt_is_long() -> None:
    inner = Flaky(0)
    turns = [Message(role="user", content="x" * 400) for _ in range(5)]
    await SummarisingLLM(inner, FakeLLM(["short"]), max_tokens=100).complete(turns)
    sent = inner.seen[0]
    assert len(sent) == 3
    assert "short" in sent[1].content


async def test_guardrails_refuse_an_empty_prompt_and_an_empty_reply() -> None:
    with pytest.raises(GuardrailError):
        await GuardedLLM(Flaky(0)).complete([Message(role="user", content="")])
    with pytest.raises(GuardrailError):
        await GuardedLLM(Flaky(0, reply="")).complete(HELLO)


async def test_stack_retries_then_falls_back_in_order() -> None:
    primary, backup = Flaky(99), Flaky(0, "from backup")
    # one attempt each, so the test needs no sleeping
    from excelrag.llm.middleware.stack import StackConfig

    stack = build_llm_stack(primary, backup, config=StackConfig(retry_attempts=1))
    assert (await stack.complete(HELLO)).text == "from backup"
