# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 7 built except real runs; 8 first slice built; 9 docs done. Phases 3–8 are merged (PR #12–#18).
- branch: `phase/09-finish` (from `main`)
- built this session: τ (`DECLINE_THRESHOLD`, `eval/sweeps.py`, reason `low_score`); gate tool (`eval/gate.py`, `make eval-gate`; no CI step yet: stub reports are gitignored, so CI has no baseline); LLM middleware stack (ADR-0008); request-id middleware on the API; graceful degradation (`model_unavailable`); one `FINAL_STAGE` constant; README; architecture §16/§16a.
- verified: 600+ unit tests, ruff, mypy --strict green. Gate is unit-tested.
- demo: `make ui` → http://127.0.0.1:5173 (recorded data; no server needed). Rebuild data: `make demo-data`.
- not done: CI gate step (needs a committed baseline report from a real run, then one line in `ci.yml`)
- not done (no numbers exist for these; do not quote any): real A3, A4 and answer evals (need `ANTHROPIC_API_KEY`; the reranker runs out of memory on this PC); τ value (sweep needs real scores); A5 pipeline; judge κ (needs 50 human labels); labelling CLI.
- not done, needs your approval for a new dependency: generated API client (`openapi-typescript`), UI tests (`vitest`), upload screen.
- open: unit tests take ~60 s vs the 10 s rule; `eval` layer rule; Langfuse compose profile.

## Next
1. you: set `ANTHROPIC_API_KEY`, run `make eval ANSWERS=1 LIVE=1` and `make eval ABL=A4 LIVE=1`; then I run the τ sweep on those scores
2. you: approve `openapi-typescript` and `vitest` (Phase 8 leftovers)
3. you: label 50 answers for the judge κ

## Decisions
- learning mode: every task is `AI` (2026-12-03). CLAUDE.md §6.3 changed; specs 00–03 headings updated.
- spec 01 grilled (2026-12-03): eval set v1 = 30 questions; no Faker; `openpyxl` + dev-only `pandas` approved; see the spec's Decisions section.
- testing scope: integration tests re-enabled for Phase 3 (testcontainers, `make test-int`, CI job) (2026-12-04).

- LangChain allowed behind Protocols (ADR-0005, 2026-12-03). Tracing: keep OTel in code; viewer (Langfuse or LangSmith) decided in Phase 7; hosted viewers see prompt text = privacy risk.
- architecture rules (CLAUDE.md §8): layered packages, single source of truth, separation of concerns, no utils/helpers files.

- ports: a local PostgreSQL 18 service uses 5432 on the user's machine, so Docker Postgres publishes on 5433 (`POSTGRES_PORT`).
- BM25: pg_search 0.27.1 (ADR-0004); `relaxed_order` iterative scan required; code columns need the whitespace tokenizer and clean spacing (Phase 3 test).

## Blockers
- CI start delay: GitHub starts runs many minutes late, in bursts (2026-12-03: push runs for 5e7319c and 9272b6c appeared together). Push and PR triggers both work. Wait before you judge a run; check with `gh run list`.
- no branch protection: rulesets need GitHub Pro or a public repo (API 403). User will not upgrade. "CI must pass before merge" is a manual rule: check the PR run before you merge.

## Phases
| # | phase | status |
|---|---|---|
| 0 | foundations | done; merged (PR #6, #9) |
| 1 | synthetic data + eval | done; merged (PR #10); review of 10 questions + Slide 15 cases open |
| 2 | ingestion | done; merged (PR #11); snapshot review open |
| 3 | chunking + indexing | done; merged (PR #12) |
| 4 | retrieval | done; merged (PR #14); A3 report open |
| 5 | generation + grounding | done; merged (PR #15); real answer eval open |
| 6 | router + SQL tool | done; merged (PR #16); real A4 eval open |
| 7 | observability + eval hardening | built 7.1–7.7 (PR #18 merged; τ and gate on this branch); real sweeps, A5, labels open |
| 8 | frontend | demo UI merged (PR #17); upload screen, API client, tests open (need dependency approval) |
| 9 | polish + extras | README, ADR-0008, architecture layout done; feedback → eval promotion not built |

## Session log (last 10 only; newest first)
- 2026-12-07: merged PR #16–#18 (CI fixes: Linux OOM test, gitleaks false positives); built τ, sweeps, gate, LLM middleware stack, request-id middleware, README.
- 2026-12-06: built Phase 8 demo UI and Phase 7 (tracing, failure stages, eval v2, judge).
- 2026-12-05: built Phase 6 (6.1–6.7), reviewed with 2 sub-agents, fixed the findings.
- 2026-12-05: built Phase 5 (5.1–5.7), reviewed with 2 sub-agents, fixed the findings.
- 2026-12-05: built Phase 4 (4.1–4.7); ran A0–A2 on the 30 questions; A3 blocked by memory.
- 2026-12-04: built Phase 3 in one go (3.1–3.7): row rendering, row-groups, embedder, DB + migration, repository, versioning, queue, worker, upload API, dev JWT.
- 2026-12-03: built tasks 2.3–2.10 (identifiers, column lexicon, merged cells, segmenter, header detection, profiler, display values, limits, reader, pipeline, `excelrag inspect`); real-style fixtures found 6 defects, all fixed.
- 2026-12-03: built task 2.2 (dates and periods).
- 2026-12-03: PR #10 merged (phase 1 done); grilled spec 02; created `phase/02-ingestion`; built task 2.1 (Indian number parsing).
- 2026-12-03: PR #9 merged (phase 0 done); grilled spec 01; created `phase/01-synthetic-data-and-eval`; built task 1.1 (retrieval metrics).
- 2026-12-03: built tasks 0.4 (fakes), 0.5 (CI), 0.2 (health, worker, compose), 0.3 (BM25 spike, ADR-0004); ADR-0005 (LangChain allowed); architecture rules in CLAUDE.md; PR #6 merged before the last 2 commits.
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
