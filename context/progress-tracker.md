# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 5 — Generation and grounding (tasks 5.1–5.7 built and reviewed; real answer eval not run)
- spec: `context/feature-specs/05-generation-and-grounding.md`
- task: none active; next = your review, push + PR for `phase/05-generation-and-grounding` (needs your yes)
- branch: `phase/05-generation-and-grounding` from `main` after PR #14; commits `721a601` (5.1–5.5), `01b964b` (5.6–5.7), `c19aa70` (review fixes)
- status: 416 unit tests green; 46 integration tests green; ruff, mypy --strict clean. Built: `llm/{pricing,pricing.toml,anthropic_client,replay}.py`, `generation/{prompt,answer,verify,decline,result}.py`, `services/{answer_service,answer_wiring}.py`, `api/routers/query.py` (`POST /v1/query`), `eval/{access_rules,answer_pipeline,real_run}.py`, `eval/metrics/answer.py`, report section "Answer metrics". Dependency added: `anthropic`. Spec change: `pricing.toml` instead of `.yaml`.
- review (2 sub-agents) found and fixed: verifier let answers with no claims and unchecked numbers in the answer text pass; lakh in sources was not scaled; prompt fencing missed tabs, new lines and case; retry message gave a Python dict; LLM failure gave 500 (now 502); number-finding code was copied (now `find_numbers`); model ID copy in compose removed.
- open 1: the real answer eval (`make eval ANSWERS=1 LIVE=1`) is not run: it needs `ANTHROPIC_API_KEY` in your environment and the reranker to load (A3 failed twice for memory in Phase 4). `data/eval/replies/` does not exist yet, so a replay run fails until a live run records it.
- open 2: A3 (rerank) report from Phase 4 is still missing (same memory problem).
- open 3: unit tests take about 33 s; CLAUDE.md §8 says under 10 s. Decide: speed up, or change the rule.
- open 4: eval imports `services` (eval is not in the CLAUDE.md §8 layer list). Decide where `eval` sits, or accept.
- open from before: 10k insert test is load-dependent; selective-filter test does not prove `relaxed_order`; Docker build with CPU torch; Windows API note; GST state table; `.xls` fixture; Slide 15 cases; review of 10 questions and Phase 2 snapshots.

## Next
1. you: say yes to push and open the PR for Phase 5; set `ANTHROPIC_API_KEY` when you want the real answer eval
2. you: decide open 3 and open 4
3. Phase 6: spec 06 grilled in 2 rounds (decisions 1–16 in the spec); next = plan for task 6.1 after PR #15 is merged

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
| 5 | generation + grounding | built (5.1–5.7); real answer eval open |
| 6 | router + SQL tool | spec grilled; not started |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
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
