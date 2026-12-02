# Issue tracker: phase specs (local markdown)

This repo has no separate issue tracker. Work is tracked in two places:

- **Specs**: `context/feature-specs/NN-<phase>.md`, one file per build phase. Each spec has a `## Tasks` section. Each task (`### N.M Title — Mode`) is one ticket. One task = one session.
- **Status**: `context/progress-tracker.md` (active phase, active task, next steps, blockers). Each spec also has a `status:` line at the top.

## When a skill says "publish to the issue tracker"
- A new spec: create `context/feature-specs/NN-<slug>.md` with the template of the existing specs (≤ 150 lines). Add it to the phase table in `context/project-overview.md` and `context/progress-tracker.md`.
- New tickets for an existing spec: add `### N.M` tasks to that spec's `## Tasks` section, each with a TDD test list and the mode `AI` (the only mode since 2026-12-03).

## When a skill says "fetch the relevant ticket"
Read the active spec named in `context/progress-tracker.md`, and the task named there. The user may also pass a spec path and task number.

## Status values
`not started` · `in progress` · `blocked` · `done`. Keep them in the spec `status:` line and in the tracker.

## Comments
None. Decisions go to `context/adr/`. Short notes go to the tracker session log.
