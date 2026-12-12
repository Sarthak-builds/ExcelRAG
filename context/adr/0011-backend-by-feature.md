---
status: accepted
supersedes: the layer chain in CLAUDE.md §8 and architecture.md §3
---

# Backend by feature

## Decision
1. The backend has three **features** and a set of **shared** packages:
   - `features/ingest/`: ingestion, chunking, indexing, the ingest service.
   - `features/query/`: retrieval, routing, SQL tool (`sql/`), generation, graphs (`orchestration`), memory, and the query, answer and conversation services.
   - `features/evaluate/`: eval, synth, demo.
   - shared: `core`, `db`, `llm`, `access`, and two new ones: `formats/` (from `ingestion/normalize`: Indian numbers, codes, GSTIN, dates) and `embedding/` (from `indexing/embedder.py`: `Embedder`, `Vector`, bge-m3, fake). `SnapshotColumn` moves to `db/`. `CellValue` moves with the formats (`formats/cell_value.py`): the format helpers need it, so `ingestion` imports it from `formats`.
2. Entry points stay at the top level and are thin: `api/` (routers), `mcp_server/`, and the worker main in `workers/`. They call the features.
3. **Import rule:** a feature imports shared packages only. `evaluate` may also import `ingest` and `query`, because it runs both. A test scans the imports and fails on a break of this rule. It uses no new dependency.
4. Inside a feature the stage packages stay (one module = one concern). Only the grouping changes.
5. No behaviour change. The move is `git mv` plus import fixes, one feature per commit, with all tests green after each commit.

## Reasons
- Today one feature is spread over `api/`, `services/`, a stage package and `orchestration/`. A change to it touches four trees.
- The old rule (`api → services → stages → db`) did not hold: `retrieval`, `generation` and `tools` import `ingestion` and `indexing` code (number parsing, `GSTIN` check, `Embedder`). Those are shared concepts, not ingest internals. Naming them as shared packages makes the real dependency visible.
- The frontend is already feature-based (`src/features/`). The backend now follows the same idea.

## Limits
- `access/` stays the only place that writes the access rule (CLAUDE.md §10).
- LangGraph types stay in the query graphs (ADR-0009). The ADRs that name old paths (`tools/sql/guard.py`, `orchestration/`) stay valid: only the folder moved.
- Alembic migrations, API routes and the database are not touched.

## Considered
- Leave the stage packages and only write the rule: cheapest, but the friction (one feature over four trees) stays.
- Move the routers into each feature: one fewer hop, but the endpoints would no longer be visible in one folder. Rejected.
- An import-linter package: a good tool, but a new dependency. Rejected for now.

## Consequences
About 150 files move and every import changes. `git log --follow` keeps the history. CLAUDE.md §8 and §9, architecture.md §3 and §16, the README map and `frontend/src/features/documentation/docs.ts` (backend paths) change with each move.
