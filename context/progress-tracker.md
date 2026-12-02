# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 0 — Foundations
- spec: `context/feature-specs/00-foundations.md`
- task: 0.4 done; 0.5 CI: check job green, secrets job fix pending; next 0.2
- branch: `phase/00-foundations` (from main, clean)
- status: 8 unit tests green; PR #6 (draft) open; gitleaks permission fix not yet committed

## Next
1. commit + push the gitleaks permission fix; confirm the PR #6 run is green
2. 0.2 compose + health → 0.3 spike → ADR-0004
3. install GNU make (`make test` / `make lint` not run yet)
4. create root `.env` from `.env.example` (needed from 0.2)

## Decisions
- testing scope: unit tests only; no integration or end-to-end tests until the user re-enables them (2026-12-03). Spike 0.3 = manual script.

## Blockers
- CI `secrets` job failed on PR #5 (2026-12-03): gitleaks-action got 403 listing PR commits. Fix pushed in b6bfb02 (job permission `pull-requests: read`); confirm on the next PR run. The `check` job (lint, test, audit) passed.
- CI start delay: GitHub starts runs many minutes late, in bursts (2026-12-03: push runs for 5e7319c and 9272b6c appeared together). Push and PR triggers both work. Wait before you judge a run; check with `gh run list`.
- no branch protection: rulesets need GitHub Pro or a public repo (API 403). User will not upgrade. "CI must pass before merge" is a manual rule: check the PR run before you merge.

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
