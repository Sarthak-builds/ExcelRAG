# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 2 — Ingestion (tasks 2.1–2.10 built; waiting for your review of the snapshots)
- spec: `context/feature-specs/02-ingestion.md`
- task: none active; next = code review of the branch, then PR (needs your yes), then Phase 3 (spec 03: grill it first)
- branch: `phase/02-ingestion` (from `main` at `65dfc1f`); 5 commits not pushed yet: `1c76e3b` docs, `baecd9e` 2.1, `16d243b` 2.2, `0e5d2d0` 2.3–2.7, `9c80c6c` 2.8–2.10
- status: 275 unit tests green (14 snapshots); ruff, mypy --strict, pip-audit clean; `uv run --directory backend excelrag inspect <file>` works. Built: `ingestion/{limits,reader,merged_cells,segmenter,header_detect,profiler,pipeline,inspection,models,cell_value}.py`, `ingestion/normalize/{numbers_inr,dates,identifiers,gst_states,columns_i18n,display}.py`, `lexicon/columns.toml`, `cli.py`. Dependencies added (approved in the grill): `defusedxml`, `python-calamine`, dev `hypothesis`, dev `syrupy`.
- found by the real-style fixtures (Tally ledger, GSTR-1, stock register) and fixed: a totals row label broke date conversion and GSTIN checks; two-row headers with the group row above the best row; title lines above a header; codes (voucher no.) turned into numbers; text dates typed as text; datetime printed as `T00:00:00`. Phase 1 bugs found and fixed: `format_inr` negatives; the generator crashed for fewer than 18 SKUs; the injection text was never written to the inventory file (an old snapshot had recorded it).
- open 1: unit tests take about 16 s; CLAUDE.md §8 says under 10 s. About 5 s is imports (pandas, openpyxl, hypothesis), about 11 s is the tests (workbook files are written many times). Options: speed up, or change the rule to 20 s.
- open 2: coverage ≥ 85 % on `ingestion/` is not measured: `pytest-cov` is not installed (needs your approval, dev only).
- open 3: the GST state table (`gst_states.py`) is from third-party lists, not yet checked against gst.gov.in; code 99 is disputed (Centre Jurisdiction vs Other Country).
- open 4: `.xls` is read through calamine but tested only on an `.xlsx` file (no real `.xls` fixture); a `.xls` gives values only (no formats, merged cells or hidden rows).
- open from Phase 1: send the six Slide 15 cases; review the 10 questions (q001, q006, q008, q011, q015, q021, q024, q026, q028, q030).

## Next
1. you: review the snapshots in `backend/tests/unit/ingestion/__snapshots__/test_inspect.ambr` (right columns, right types, right flags); decide open 1 and open 2
2. `/code-review` of the branch against spec 02, then a PR for `phase/02-ingestion` (needs your yes); you merge it with a merge commit
3. you: create root `.env` from `.env.example`; install GNU make (optional)
4. Phase 3: `/grill-with-docs` on spec 03

## Decisions
- learning mode: every task is `AI` (2026-12-03). CLAUDE.md §6.3 changed; specs 00–03 headings updated.
- spec 01 grilled (2026-12-03): eval set v1 = 30 questions; no Faker; `openpyxl` + dev-only `pandas` approved; see the spec's Decisions section.
- testing scope: unit tests only; no integration or end-to-end tests until the user re-enables them (2026-12-03). Spike 0.3 = manual script.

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
| 2 | ingestion | built (2.1–2.10); snapshot review open |
| 3 | chunking + indexing | not started |
| 4 | retrieval | no spec |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
- 2026-12-03: built tasks 2.3–2.10 (identifiers, column lexicon, merged cells, segmenter, header detection, profiler, display values, limits, reader, pipeline, `excelrag inspect`); real-style fixtures found 6 defects, all fixed.
- 2026-12-03: built task 2.2 (dates and periods).
- 2026-12-03: PR #10 merged (phase 1 done); grilled spec 02; created `phase/02-ingestion`; built task 2.1 (Indian number parsing).
- 2026-12-03: PR #9 merged (phase 0 done); grilled spec 01; created `phase/01-synthetic-data-and-eval`; built task 1.1 (retrieval metrics).
- 2026-12-03: built tasks 0.4 (fakes), 0.5 (CI), 0.2 (health, worker, compose), 0.3 (BM25 spike, ADR-0004); ADR-0005 (LangChain allowed); architecture rules in CLAUDE.md; PR #6 merged before the last 2 commits.
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
