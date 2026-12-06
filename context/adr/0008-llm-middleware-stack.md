---
status: accepted
---

# LLM calls go through a middleware stack (decorators on `LLMClient`)

Every model call can fail, run long, cost too much or carry personal data. We handle each concern in one small class that wraps an `LLMClient` and is itself an `LLMClient`. `llm/middleware/stack.py` fixes the order, in one place.

Outside to inside: guardrails → PII → human review → summarise → budget → fallback → retry → model.

| class | job |
|---|---|
| `GuardedLLM` | refuse empty or too long prompts and empty replies (cheap checks; the verifier still checks facts) |
| `PiiLLM` | `flag` (log count, default), `mask` (replace GSTIN, PAN, email, phone) or `off`; rules from `core/redact.py` |
| `ReviewedLLM` | a prompt with many personal identifiers needs a person (`ReviewGate`); default gate denies |
| `SummarisingLLM` | replace middle turns with a summary when the prompt is over the token limit |
| `LimitedLLM` | a budget of calls and tokens per process; a spent budget is never retried |
| `FallbackLLM` | use the backup model when the main model fails |
| `RetryingLLM` | exponential backoff (delay × 2ⁿ) |

Graceful degradation is in `AnswerService`: if the model fails (`LLMError`) the answer is a decline `model_unavailable` that still carries the matched rows; a guardrail or review stop gives `blocked`. The API returns 200 with that decline, not a 5xx.

Considered: LangChain callbacks (one more framework in the call path, ADR-0005 keeps it out); a single big "safe call" function (mixes seven concerns).
Consequence: a new concern is a new file plus one line in `stack.py`. Tests use fakes (`Flaky`, `FakeLLM`), not mocks.
