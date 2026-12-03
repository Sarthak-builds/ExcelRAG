# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 2 — Ingestion (grilled 2026-12-03; tasks 2.1, 2.2 built; 2.3–2.10 not started)
- spec: `context/feature-specs/02-ingestion.md`
- task: none active; next = 2.3 Identifiers (moves the GSTIN checksum from `synth/providers_in.py`)
- branch: `phase/02-ingestion` (from `main` at `65dfc1f`; Phase 1 merged via PR #10)
- status: 116 unit tests green; ruff, mypy --strict, pip-audit clean; 2.1 done: `ingestion/normalize/numbers_inr.py` (`parse_inr`, `format_inr`), `InvalidNumberError`; `hypothesis` added (dev). `format_inr` moved here from `synth/`; it had a Phase 1 bug with negative amounts (`-,12,345.00`), fixed with a direct test. 2.2 done: `ingestion/normalize/dates.py` (`parse_date`, `parse_date_column` with day-first vote and `ambiguous`, `excel_serial_to_date`, `parse_period`, `fy_period` moved from `synth/`), `InvalidDateError`. A bad cell in a date column raises; task 2.10 must catch it per cell and flag it. Not built: Hindi month names and Devanagari digits in dates (add when a fixture needs them).
- rule: `Cr` always means crore; credit must be written `credit` (decision 2026-12-03). Risk: a real ledger cell like `12,500 Cr` reads as 125 billion. Task 2.10 should flag crore-sized amounts in columns whose other cells are small.
- open from Phase 1: send the six Slide 15 cases (golden test is a constructed example); review the 10 questions (q001, q006, q008, q011, q015, q021, q024, q026, q028, q030)

## Next
1. task 2.3 identifiers (GSTIN checksum moves here; state code → state; HSN, PAN, invoice patterns); plan first, wait for approval
2. you: create root `.env` from `.env.example` (letters/digits password; same in POSTGRES_PASSWORD and DATABASE_URL); install GNU make (optional)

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
| 2 | ingestion | in progress (2.1, 2.2 built) |
| 3 | chunking + indexing | not started |
| 4 | retrieval | no spec |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
- 2026-12-03: built task 2.2 (dates and periods).
- 2026-12-03: PR #10 merged (phase 1 done); grilled spec 02; created `phase/02-ingestion`; built task 2.1 (Indian number parsing).
- 2026-12-03: PR #9 merged (phase 0 done); grilled spec 01; created `phase/01-synthetic-data-and-eval`; built task 1.1 (retrieval metrics).
- 2026-12-03: built tasks 0.4 (fakes), 0.5 (CI), 0.2 (health, worker, compose), 0.3 (BM25 spike, ADR-0004); ADR-0005 (LangChain allowed); architecture rules in CLAUDE.md; PR #6 merged before the last 2 commits.
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
