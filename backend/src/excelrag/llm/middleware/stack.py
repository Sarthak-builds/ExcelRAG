from pydantic import BaseModel

from excelrag.llm.base import LLMClient
from excelrag.llm.middleware.fallback import FallbackLLM
from excelrag.llm.middleware.guardrails import GuardedLLM
from excelrag.llm.middleware.limit import LimitedLLM
from excelrag.llm.middleware.pii import PiiLLM, PiiMode
from excelrag.llm.middleware.retry import RetryingLLM
from excelrag.llm.middleware.review import DenyAllGate, ReviewedLLM, ReviewGate
from excelrag.llm.middleware.summarise import SummarisingLLM


class StackConfig(BaseModel):
    retry_attempts: int = 3
    retry_base_delay: float = 0.5
    max_calls: int = 10_000
    max_tokens: int = 5_000_000
    pii_mode: PiiMode = "flag"
    review_max_pii: int = 20
    summarise_over_tokens: int = 30_000
    guard_max_chars: int = 200_000


def build_llm_stack(
    primary: LLMClient,
    backup: LLMClient | None = None,
    *,
    config: StackConfig | None = None,
    gate: ReviewGate | None = None,
) -> LLMClient:
    """The one place that fixes the order. Outside to inside:
    guardrails -> PII -> human review -> summarise -> budget -> fallback -> retry -> model.
    Guardrails run first (cheap, refuse early). Retry sits closest to the model so a fallback
    only starts after the main model failed all its attempts. The budget counts logical calls."""
    cfg = config or StackConfig()

    def retrying(client: LLMClient) -> LLMClient:
        return RetryingLLM(client, cfg.retry_attempts, cfg.retry_base_delay)

    model: LLMClient = retrying(primary)
    if backup is not None:
        model = FallbackLLM(model, retrying(backup))
    model = LimitedLLM(model, cfg.max_calls, cfg.max_tokens)
    model = SummarisingLLM(model, primary, cfg.summarise_over_tokens)
    model = ReviewedLLM(model, gate or DenyAllGate(), cfg.review_max_pii)
    model = PiiLLM(model, cfg.pii_mode)
    return GuardedLLM(model, cfg.guard_max_chars)
