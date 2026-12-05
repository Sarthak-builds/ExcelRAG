# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 4 — Retrieval (tasks 4.1–4.7 built; A3 report open)
- spec: `context/feature-specs/04-retrieval.md` (has Results)
- task: none active; next = your review, PR for `phase/04-retrieval` (needs your yes), A3 run
- branch: `phase/04-retrieval`; commits: 4.1 `226cfd1`, 4.2 `fbc433e`, 4.3, 4.4–4.6 `1097164`, 4.7 `db82b19`; docs + A0–A2 reports not yet committed
- status: 345 unit tests green; 46 integration tests green (real ParadeDB); ruff, mypy --strict clean. Built: `retrieval/{query,filters,index,vector,keyword,fusion,rerank,retriever}.py`, `eval/{baseline_chunks,baseline_store,loader,ablations}.py`, migration 0002 (`chunks_baseline`), `sheet_access` in `index_workbook`, `make eval ABL=…`.
- results (reports in `docs/eval-reports/2026-12-05-A*.md`; 19 scored questions, k=5): recall@5 A0 0.75, A1 0.53, A2 0.79; exact-code recall A0 0.50, A1 0.33, A2 0.67. A1 < A0: the "A1 ≥ A0 on exact codes" aim is not met (reported, not a gate). Equal-weight RRF lets vector ranks outweigh a perfect BM25 hit (q001, q002 stay 0). Corpus is only 47 row-groups.
- open 1 (A3): `make eval ABL=A3 --reuse` failed twice: the reranker (2.3 GB) ran out of memory while loading (3 GB free of 16). Options: close other programs and retry; load in half precision; or run it on the GPU build of torch. The reranker code and fallback are tested with fakes only; `tests/slow/test_bge_reranker.py` is written but not run.
- open 2: unit tests take about 30–45 s under load; CLAUDE.md §8 says under 10 s. Decide: speed up, or change the rule.
- open 3: the 10k bulk insert test (60 s limit) took 82 s once when the machine was busy; it passed in the last run. Time-based test, load-dependent.
- open 4: the selective-filter vector test does not prove `relaxed_order` (planner uses an exact scan at test sizes).
- open from before: Docker build with CPU torch, Windows API note, `sheets` table (Phase 6), GST state table check, `.xls` fixture, Slide 15 cases, review of 10 questions and Phase 2 snapshots.

## Next
1. you: say yes to commit the docs and A0–A2 reports, then push and PR for Phase 4
2. you: decide open 1 (A3) and open 2
3. Phase 5: spec 05 grilled in 2 rounds (decisions 1–13 in the spec); next = plan for task 5.1 after PR #14 is merged. PR #14 (phase 4) is open; check CI, you merge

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
| 4 | retrieval | built (4.1–4.7); A3 report open |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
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
