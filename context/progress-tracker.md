# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 0 — Foundations (all 5 tasks built and pushed; last 2 commits not on `main` yet)
- spec: `context/feature-specs/00-foundations.md`
- task: none active; next = Phase 1 (spec 01: synthetic data + eval), grill it first
- branch: `phase/00-foundations` (level with `origin`)
- status: 12 unit tests green; ruff, mypy --strict, pip-audit clean; CI green on push for `e50925c`; stack verified by hand with docker compose (healthz 200, readyz 200, worker stops clean on SIGTERM, vector 0.8.6 + pg_search 0.27.1 present); ADR-0004 written
- gap: PR #6 merged at `b743868`. Commits `0479133` (ADR-0005, architecture rules) and `e50925c` (health, worker, compose, spike) are only on the remote phase branch. A second PR is needed.

## Next
1. open a second PR `phase/00-foundations` → `main` (needs your yes); check its CI run; you merge it (merge commit)
2. you: create root `.env` from `.env.example` (set a letters/digits password; same in POSTGRES_PASSWORD and DATABASE_URL); install GNU make (optional)
3. spec 01 is grilled (decisions in the spec). Create branch `phase/01-synthetic-data-and-eval` from `main` after the 2nd PR for phase 0 is merged, then build 1.1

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
| 0 | foundations | built; PR #6 merged (partial); 2nd PR to open |
| 1 | synthetic data + eval | not started |
| 2 | ingestion | not started |
| 3 | chunking + indexing | not started |
| 4 | retrieval | no spec |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
- 2026-12-03: built tasks 0.4 (fakes), 0.5 (CI), 0.2 (health, worker, compose), 0.3 (BM25 spike, ADR-0004); ADR-0005 (LangChain allowed); architecture rules in CLAUDE.md; PR #6 merged before the last 2 commits.
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
