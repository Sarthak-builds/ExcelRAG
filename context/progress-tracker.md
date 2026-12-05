# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 6 — Router and SQL tool (tasks 6.1–6.7 built and reviewed; real A4 eval not run)
- spec: `context/feature-specs/06-router-and-sql-tool.md`
- task: none active; next = your review, push + PR for `phase/06-router-and-sql-tool` (stacked on PR #15), then Phase 7
- branch: `phase/06-router-and-sql-tool` from `phase/05-generation-and-grounding` (PR #15 still open: merge it first, or the Phase 6 PR also shows Phase 5 commits)
- status: 530 unit tests green; integration tests green (run before the review fixes: 51); ruff, mypy --strict clean. Built: `ingestion/snapshot.py`, migration 0003 (`workbook_tables`), `tools/sql/{guard,executor,catalog,context,generate,render,provenance}.py`, `routing/router.py`, `services/{query_service,query_wiring}.py`, `core/fencing.py`, `eval/{query_pipeline,metrics/routing}.py`. Dependencies added (approved): `duckdb`, `sqlglot`.
- review (2 sub-agents) found and fixed: the verifier accepted numbers from the SQL text and row ranges; the guard let `LIMIT n PERCENT`, `LIMIT n BY`, `UNNEST`, `generate_series`, `repeat` and recursive CTEs through; wiring was copied between the API and the eval (now `sql_limits`, `tables_lookup`); two small fencing and quoting gaps.
- not fixed (judgement): about 50 new test names lack `_when_<condition>`; `route: str` could use the `Route` type; `QueryService.answer` branches by route in one function; the guard's CTE scope is global.
- open 1: real A4 eval (`make eval ABL=A4 LIVE=1`) needs `ANTHROPIC_API_KEY`, the reranker (memory) and the eval database; `data/eval/replies/` is still empty.
- open 2: unit tests take about 40 s; CLAUDE.md §8 says under 10 s.
- open 3: a big table is read into DuckDB on every SQL question; measure before changing.
- open from before: A3 report; PR #15 merge; `eval` layer rule; selective-filter test; Docker build; Windows API note; GST table; `.xls`; Slide 15; review of 10 questions and Phase 2 snapshots.

## Next
1. you: merge PR #15, then say yes to push and open the PR for Phase 6
2. you: set `ANTHROPIC_API_KEY` for the real evals (A3-answer, A4); decide open 2
3. Phase 7: spec 07 (observability + eval hardening), `/grill-with-docs`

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
| 6 | router + SQL tool | built (6.1–6.7); real A4 eval open |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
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
