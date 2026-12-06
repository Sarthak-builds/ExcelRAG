# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 8 (first slice, for the interview demo) — frontend built; Phase 6 built (PR not opened); Phase 7 spec drafted
- spec: `context/feature-specs/08-frontend.md`; design tokens in `context/design.md`
- branch: `phase/08-frontend` (from `phase/06-router-and-sql-tool`; Phase 5 is merged, Phase 6 is not pushed)
- demo: `make ui` → http://localhost:5173 (use `127.0.0.1` if another app owns `localhost:5173`). Screens: Pipeline, Workbooks, Row-groups, Search, SQL tool, Evals, Ask live, Raw files. All but Ask live read recorded files in `frontend/public/demo/` (rebuild: `make demo-data`; with search: `make demo-data RETRIEVAL=1`, needs Postgres + bge-m3). No server needed for the demo.
- recorded data is real: parsed workbooks, 169 row-groups (102 current), table snapshots, 13 guard verdicts, 7 reference SQL results equal to ground truth, search stages of A2 for 30 questions, saved eval scores A0–A2. Not recorded: reranker and answer model (no key; memory).
- correction: earlier docs said the corpus has 47 row-groups; that came from a word count. With the real tokenizer it is 102 current (169 total). Spec 04 and this file are fixed.
- verified: 530 unit tests, ruff, mypy --strict green; `npm run typecheck` and `npm run build` green; all 8 screens render in the dev server (checked by script; no screenshot, the preview window was hidden).
- not done: screenshots by eye; generated API client; UI tests; Phase 6 PR; Phase 7 grill round 2; real A3/A4/answer evals (need key, memory).
- open: unit tests 40 s vs 10 s rule; `eval` layer rule; A3 report; judge key.

## Next
1. you: look at the UI (`make ui`), tell me what to change
2. you: push and PR for Phase 6 and Phase 8 (needs your yes)
3. Phase 7: finish the grill (spec 07), then build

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
| 8 | frontend | first slice built (demo UI); upload screen, API client, tests open |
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
