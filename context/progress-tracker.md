# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 0 — Foundations
- spec: `context/feature-specs/00-foundations.md`
- task: 0.1 repo skeleton
- branch: `docs/bootstrap-prompt` (work not committed; move to `phase/00-foundations`)
- status: 0.1 built + reviewed, 3 unit tests green, ruff + mypy clean; not committed

## Next
1. commit docs/settings on `docs/bootstrap-prompt`, PR, merge; then create `phase/00-foundations` and commit 0.1 there
2. install GNU make (`make test` / `make lint` not run yet)
3. create root `.env` from `.env.example`
4. 0.5 CI → 0.4 fakes → 0.2 compose + health → 0.3 spike → ADR-0004

## Blockers
- none

## Phases
| # | phase | status |
|---|---|---|
| 0 | foundations | not started |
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
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
