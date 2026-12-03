# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 3 — Chunking and indexing (tasks 3.1–3.7 built; real-model test and your review open)
- spec: `context/feature-specs/03-chunking-and-indexing.md`
- task: none active; next = code review (done below), PR for `phase/03-chunking-and-indexing` (needs your yes), then Phase 4 (no spec yet: `/to-spec`, then grill)
- branch: `phase/03-chunking-and-indexing` (from `main` after PR #11)
- status: unit tests green (14 snapshots); 22 integration tests green against a real ParadeDB container; ruff, mypy --strict clean. Built: `chunking/{render,row_group,tokens,workbook}.py`, `indexing/{embedder,records,repository,versioning}.py`, `db/{models,session}.py`, `migrations/versions/0001_initial.py`, `core/security.py`, `services/ingest_service.py`, `api/routers/{workbooks,dev_auth}.py`, `workers/{queue,ingest_worker,runner,__main__}.py`. ADR-0006 (dev JWT), ADR-0007 (Postgres queue).
- open 1: unit tests take about 20–35 s (with coverage); CLAUDE.md §8 says under 10 s. Decide: speed up, or change the rule.
- open 2: the real bge-m3 tests (`make test-slow`, `MODEL_CACHE_DIR=D:/hf-cache`) are written but not yet run (2+ GB download).
- open 3: Docker image build with the CPU torch is not tested here; `make dev` is untested for Phase 3 (the API needs `ENV=dev` and a root `.env`).
- open 4: on Windows the API must run in Docker (psycopg async needs the selector loop; uvicorn on Windows uses another one).
- open 5: coverage on `ingestion/ chunking/ eval/metrics/` is 98 % (measured with pytest-cov).
- open from before: GST state table check; `.xls` fixture; Slide 15 cases; review of 10 questions and of the Phase 2 snapshots.

## Next
1. you: say yes to the PR for Phase 3 (and to commits); decide open 1; run `make test-slow` if you want the real model checked
2. you: create root `.env` from `.env.example`; install GNU make (optional)
3. Phase 4: `/to-spec` for retrieval, then `/grill-with-docs`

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
| 3 | chunking + indexing | built (3.1–3.7); review + real-model test open |
| 4 | retrieval | no spec |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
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
