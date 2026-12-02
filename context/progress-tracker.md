# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 0 — Foundations
- spec: `context/feature-specs/00-foundations.md`
- task: 0.4 test doubles built (not committed); 0.1 done; 0.5 built, CI never ran
- branch: `phase/00-foundations` (from main, clean)
- status: 8 unit tests green, ruff + mypy + pip-audit clean; branch pushed at 5e7319c but GitHub shows 0 workflow runs

## Next
1. find why CI did not run on push (check after next push); then set `main` rule: require CI check (user, GitHub setting)
2. 0.2 compose + health → 0.3 spike → ADR-0004
3. install GNU make (`make test` / `make lint` not run yet)
4. create root `.env` from `.env.example` (needed from 0.2)

## Decisions
- testing scope: unit tests only; no integration or end-to-end tests until the user re-enables them (2026-12-03). Spike 0.3 = manual script.

## Blockers
- none

## Phases
| # | phase | status |
|---|---|---|
| 0 | foundations | in progress (0.1 done) |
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
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
