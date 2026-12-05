# 08 — Frontend (demo UI)

- status: built (first slice, for the interview demo); not grilled
- branch: `phase/08-frontend`
- arch: `architecture.md` §15; design: `context/design.md`

## Goal
A UI that shows the pipeline stage by stage, from real recorded data, so it works without Postgres, models or an API key. One live screen calls the real API when it runs.

## Concepts
- Show the evidence, not just the answer: highlighted rows, ranks across three searches, the SQL and its result.
- Recorded runs as files: each stage writes plain files (`frontend/public/demo/`), the UI reads them.
- Say what did not run (reranker, answer model) instead of faking it.

## Scope
- In: Vite + React 18 + TypeScript (strict) + Tailwind; TanStack Query for all reads; screens Pipeline, Workbooks, Row-groups, Search, SQL tool, Evals, Ask live, Raw files; light and dark paper; `make demo-data` and `make ui`.
- Out: auth screens, upload form, streaming chat, generated API client (a later task: `/v1/query` types are written by hand in `Ask.tsx` for now), Playwright tests, i18n of the UI text.

## Acceptance criteria
- Given `frontend/public/demo/` exists, then every screen except Ask live loads with no server.
- Given a question, then the Pipeline screen shows route, ranks of the labelled evidence in vector, BM25 and fused lists, and (for aggregates) the SQL and its result against the ground truth.
- Given the Search screen, then lines join the same row-group across lists and the labelled evidence is highlighted.
- Given the API is down, then Ask live shows an error with the command to start it.
- `npm run typecheck` and `npm run build` pass.

## Tasks
### 8.1 Demo data — AI (done)
`excelrag/demo/` writes: parsed workbooks, row-groups, table snapshots (CSV), guard verdicts, reference SQL results, questions, saved eval scores, and recorded search stages.
### 8.2 Shell, tokens, screens — AI (done)
### 8.3 Later: generated API client, upload screen, answer streaming, UI tests — not started

## Known limits
- Recorded search used ablation A2: no reranker, no answer model. The Pipeline screen says so.
- Live answers need `ANTHROPIC_API_KEY` and the models; not tested end to end.
- `/v1/query` types in `Ask.tsx` are hand-written (CLAUDE.md §8 wants a generated client).
