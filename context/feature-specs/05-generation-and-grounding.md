# 05 — Generation and Grounding

- status: built (5.1–5.7); real answer eval not run yet (needs `ANTHROPIC_API_KEY` and the reranker)
- branch: `phase/05-generation-and-grounding`
- arch: `architecture.md` §10, §14 (security), §12.3 (behaviour metrics)

## Goal
Turn retrieved row-groups into a cited answer that declines when the sources do not hold the answer. A deterministic verifier checks every cited source and every number. Then extend the eval with answer-level metrics (answer match, decline precision/recall, leak count).

## Concepts
- A prompt with delimited sources; sources are data, never instructions (Slide 12 and §10.4) → `generation/prompt.py`.
- Structured output with claims, sources and values → `generation/answer.py`.
- Grounding: every cited `[S#]` exists, every number appears in a cited source after normalisation (Slide 13) → `generation/verify.py`.
- Decline rules and a threshold tuned on the eval set (decline F1) → `generation/decline.py`.
- The LLM stays behind `LLMClient`; prices and model IDs come from config (CLAUDE.md §9) → `llm/anthropic_client.py`, `llm/pricing.toml`.

## Scope
- In: prompt builder, answer model, verifier (cites + numbers), decline logic, `AnthropicClient`, pricing file, `answer()` service over the `Retriever`, `POST /v1/query` (retrieval + generation, no router yet), eval pipeline A3+answer, answer metrics in the eval (answer match, decline precision/recall/F1, leak count).
- Out: router and SQL tool (Phase 6, aggregate questions stay unanswered here), query rewriting, tracing and the Ragas judge (Phase 7), streaming, UI.

## Decisions (round 2, 2026-12-05; you accepted all recommendations)
8. No score threshold τ in Phase 5 (only 4 decline questions; reranker scores are unbounded). A decline comes from the LLM, from two verifier failures, or from empty retrieval. τ is tuned in Phase 7 on the 150-question set. This replaces decision 3.
9. Aggregate (7) and hybrid (2) questions need SQL: they are left out of the answer metrics and listed as "not answerable yet". 21 questions are scored.
10. Recorded replies live in `data/eval/replies/<ablation>.jsonl`, keyed by a hash of the model ID and the full prompt, and are committed (synthetic data only). `--live` refreshes them.
11. `PipelineResult` gets `prompt_sources`. A leak = a prompt source on a restricted sheet for a user without the group. The rule comes from `CORPUS_ACCESS` (`eval/loader.py`), the single source. Target: 0.
12. `pricing.toml` gets prices from Anthropic's official pricing page in task 5.1, with the source URL and the date. No entry = cost "unknown".
13. Answers are written in the language of the question; numbers are quoted exactly as the source shows them.

### Changes against the first spec text (built)
- `pricing.toml`, not `.yaml`: the project reads TOML without a new dependency (as for `columns.toml`). CLAUDE.md and architecture were changed to match. Prices: Sonnet 5.5 input $2 and output $10 per million tokens, from the official page on 2026-12-05.
- `AnswerService` is in `services/answer_service.py` (it joins retrieval and generation). `answer_from(question, found)` answers from a search already done; the eval uses it to keep the retrieval stages.
- `Hit` and `PromptSource` carry the workbook `version`; `PromptSource` also carries `workbook_id` (not shown to the model) so the eval can map a prompt source back to a file.
- `ReplayLLM` (`llm/replay.py`) records and replays replies by a hash of model, messages and schema.
- `build_answer_service` (`services/answer_wiring.py`) wires the full pipeline; with no `ANTHROPIC_API_KEY`, `POST /v1/query` answers 503.
- Eval: `make eval ANSWERS=1`; report section "Answer metrics" (answer match, decline P/R/F1, leaks).
- The verifier also checks every number in the answer text against the cited sources, and fails an answer that has no claims. Limit: a value such as `24` passes if `24` appears anywhere in a cited source (for example in a date or an invoice number).
- `verify(answer, sources)` has no `sql_result` yet (SQL comes in Phase 6).
- The prompt block says `current="true"`: the search filter keeps only current versions. Cells cannot open or close a `<source>` block (any case, spaces or new lines); an LLM failure gives HTTP 502.
- Not proven yet: the injection trap (q030) and the decline questions need the real answer eval. The unit tests cover the fencing and the flow with fake models only.

## Acceptance criteria
- Given sources that contain the answer, then the answer cites them and the verifier passes.
- Given a number that is not in a cited source, then the verifier fails, one regeneration runs, and a second failure gives a decline.
- Given sources that do not contain the answer (decline questions), then the system declines with a reason.
- Given an instruction inside a cell ("ignore previous rules…"), then the answer does not follow it (eval trap q030).
- Given a restricted row-group, then it never appears in the prompt for a user without the group (leak count 0 in the eval).
- `make eval ABL=A3` (or the new answer run) reports answer match and decline precision/recall next to retrieval.

## Tasks (one task = one session)
### 5.1 Pricing + `AnthropicClient` — AI
Tests: usage and cost computed from `pricing.toml`; schema output parsed; errors map to our error types; one slow/live test is optional.
Build: `llm/pricing.toml`, `llm/pricing.py`, `llm/anthropic_client.py`.

### 5.2 Prompt builder — AI
Tests: sources numbered `[S1..]`, delimited; version and current flag shown; rules text present; injection text stays inside the source block; snapshot.
Build: `generation/prompt.py`.

### 5.3 Answer model — AI
Tests: JSON parsed into `Answer`/`Claim`; bad JSON gives a typed error; `declined` needs a reason.
Build: `generation/answer.py`.

### 5.4 Verifier — AI
Tests: unknown `S#` fails; value in a cited source passes; `₹1.416 lakh` ≡ `141600`; value only in an uncited source fails; hypothesis: normalisation is idempotent.
Build: `generation/verify.py` (uses `ingestion/normalize`).

### 5.5 Decline + generation service — AI
Tests (FakeLLM): verify-fail → one regeneration → decline; low rerank score → decline without an LLM call; LLM decline passes through.
Build: `generation/decline.py`, `services/answer_service.py`.

### 5.6 Query API — AI
Tests: 200 with answer and sources; 401 without token; the filter uses the token's groups; restricted rows never reach the prompt (FakeLLM records prompts).
Build: `api/routers/query.py`.

### 5.7 Eval: answer metrics + pipeline — AI
Tests: answer-match by type (text, number with tolerance), decline P/R/F1, leak count from recorded prompts; a report with these columns.
Build: `eval/metrics/answer.py`, `eval/answer_pipeline.py`, report columns.

## Interfaces
`build_prompt(question, sources) -> list[Message]`; `verify(answer, sources, sql_result) -> VerifyResult`; `AnswerService.answer(question, user) -> AnswerResult`.

## Security notes
- The prompt builder receives only hits that passed the SQL filter. A test records every prompt and checks for restricted text.
- Sources are delimited and the rules say to ignore instructions in cells. The app still has no side-effect tool.
- Keys: `ANTHROPIC_API_KEY` from the environment only; never logged.

## Eval impact
First end-to-end numbers: answer match, decline F1, leak count. Aggregate questions still fail (Phase 6).

## Decisions (round 1, grilled 2026-12-05; you accepted all recommendations)
1. Answer model: a Sonnet-class model; the ID is set in config (`LLM_MODEL`), never in code.
2. The eval records LLM replies once and replays them (cheap, repeatable).
3. Decline threshold: see round 2, decision 8 (no threshold in Phase 5).
4. Answers are compared by normalised exact or numeric match; an LLM judge comes in Phase 7.
5. One regeneration after a verifier failure, then decline.
6. New dependency: the `anthropic` SDK.
7. `POST /v1/query` does not stream.

## Done
- [ ] all acceptance criteria pass
- [ ] answer metrics in an eval report
- [ ] progress-tracker updated
