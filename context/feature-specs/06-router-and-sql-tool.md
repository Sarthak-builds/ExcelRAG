# 06 — Router and SQL Tool

- status: built (6.1–6.7); real A4 eval not run (needs `ANTHROPIC_API_KEY`, the reranker and the eval database)
- branch: `phase/06-router-and-sql-tool`
- arch: `architecture.md` §8, §9, §12.3; ADR-0002

## Goal
Answer aggregate questions ("total taxable value", "how many invoices", "total Dr for Patel Hardware") with exact numbers. A router picks the path. For aggregates the model writes one SQL `SELECT`; a guard checks it; DuckDB runs it on read-only views that hold only the tables the user may read. The answer cites `[SQL]` and the verifier checks its numbers against the SQL result. Run ablation A4 and report routing and SQL metrics.

## Concepts
- Why a language model must not do arithmetic over many rows; SQL is exact and checkable (ADR-0002).
- Routing: cheap rules first, a small model second, "not sure" falls back to HYBRID (§8.1) → `routing/`.
- Schema cards as the model's only view of the data (Phase 2 profiler) → `tools/sql/context.py`.
- A guard that parses SQL (sqlglot) and allows only what is safe: one statement, SELECT only, allow-listed views, no file or extension functions, forced LIMIT, timeout, memory cap → `tools/sql/guard.py`.
- Access control by which views exist, not by the prompt (CLAUDE.md §10) → `tools/sql/views.py`.
- Provenance: the SQL result carries the Excel row numbers so citations stay checkable → `tools/sql/executor.py`.

## Scope
- In: Parquet snapshot per table at ingest, `tables` metadata table + migration, router, schema-card context, SQL generation with one repair attempt, guard, DuckDB executor with ACL views, `[SQL]` source in the prompt and the verifier, orchestration of LOOKUP / AGGREGATE / HYBRID / OUT_OF_SCOPE, eval A4 with routing accuracy, SQL execution success and numeric match.
- Out: query rewriting for follow-ups (Phase 7), tracing and the LLM judge (Phase 7), charts and the UI (Phase 8), joins across workbooks beyond what the join hints give (later), LangGraph unless the grill says yes.

## Decisions (round 2, 2026-12-05; you accepted all recommendations)
9. Names: view = lowercase words from workbook and sheet name joined by `_` (`gst_sales_fy24_25__sales`); column = the canonical column when known (`taxable_value`, `cgst`), else a safe word from the raw header, else `col_N`; equal names get `_2`. The schema card lists the mapping and the raw header.
10. Totals rows are not in the views (the chunk text keeps them for lookup).
11. Views come only from current versions; hidden sheets are left out; no `as_of` yet.
12. The SQL result block shows each amount as the exact decimal and in Indian grouping (the verifier accepts either), at most 50 rows, and up to 100 `_row` numbers per table. The `[SQL]` source shows the SQL and the table names.
13. Limits (config): 5 s timeout, 512 MB memory, forced `LIMIT 1000`, `enable_external_access=false`, one connection per request.
14. Router: rules first (English, Hindi, Hinglish aggregation words; a detected code means LOOKUP); the model only if the rules are unsure; τ = 0.7 (config); OUT_OF_SCOPE declines only at or above τ, else HYBRID.
15. Parquet is written without pyarrow: typed rows go into a DuckDB temporary table, then `COPY` to Parquet. The worker writes the snapshot in the same job as the chunks; a failed snapshot fails the job.
16. The eval uses ground-truth numbers from the generator, replayed replies (committed), and scores the 9 SQL questions too (30 scored in total).

### Changes against the first spec text (built)
- `workbook_tables` (migration 0003) holds the Parquet snapshots; `publish` flips its `is_current` with the chunks. `index_workbook(..., snapshots=...)` writes them in the same transaction; the worker and the eval loader build the files (`ingestion/snapshot.py`, `data/tables/<workbook id>/`).
- `SnapshotColumn` also keeps the most common values and min/max of each column: the model needs them to write `WHERE warehouse = 'Indore'`.
- Views are in-memory DuckDB tables loaded from Parquet per request (file access is then switched off and the configuration locked). Cost: a big table is read on every SQL question; measure before changing.
- `tools/sql/provenance.py` lists the Excel rows of a simple one-table query (same FROM and WHERE, selecting `_row`); joins and subqueries give no list.
- `QueryService` (`services/query_service.py`) replaces `AnswerService` behind `POST /v1/query`; `AnswerService.answer_from_sources` takes sources chosen by the caller. The SQL result is a source `[SQL]` (`PromptSource.kind = "sql"`), so the same verifier checks it.
- `core/fencing.py` is the one place that fences untrusted text (prompts and schema context).
- New settings: `ROUTER_MODEL`, `ROUTER_THRESHOLD`, `SQL_TIMEOUT_SECONDS`, `SQL_MEMORY_LIMIT`, `SQL_MAX_ROWS`, `TABLES_DIR`.
- Eval: `make eval ABL=A4`; the report adds routing accuracy, SQL success and wrong routes. Known limit: the leak check looks at row-group sources only; SQL access is covered by `tests/integration/test_sql_tables.py` (a user without the group has no view).
- No LangGraph (decision 1).
- Review fixes: the verifier reads only the result rows of a `[SQL]` source (not the query text or the row ranges); the guard refuses `LIMIT n PERCENT`, `LIMIT n BY`, `UNNEST`, `generate_series`, `repeat` and recursive queries; `/v1/query` returns `kind` per source and `sql_ok`.
- Differences from the text above: numbers are `DECIMAL(28,6)` (not `(18,2)`: quantities and rates have more decimals; amounts show without trailing zeros); a question with a code and an aggregation word routes to HYBRID (not LOOKUP); SQL success is a flag in the score, so there is no `eval/metrics/sql.py`; a cell that is not a number in a number column becomes NULL in the snapshot (a column is typed `number` when 90 % of its values are numbers).
- Not shown to the user yet: a SQL timeout or a cut result is reported as a decline or in the prompt only.

## Acceptance criteria
- Given an aggregate question, then the system returns the exact number from SQL, cites `[SQL]`, and the verifier accepts it.
- Given generated SQL that is not a single SELECT on allow-listed views (`DROP`, `COPY`, `read_csv`, `ATTACH`, a second statement, a table the user may not read), then the guard rejects it and nothing runs.
- Given a user without access to a table, then no view exists for it and the SQL cannot read it, even if the model names it.
- Given a query that runs too long or returns too many rows, then it stops (timeout, `LIMIT`) and the system says so.
- Given an unsure route (confidence below the threshold), then the route is HYBRID.
- `make eval ABL=A4` reports routing accuracy, SQL execution success, numeric exact match (tolerance 0.01) and answer match for the 9 SQL questions, next to the Phase 5 metrics.

## Tasks (one task = one session)
### 6.1 Table snapshots — AI
Tests (integration): ingest writes one Parquet file per table with typed columns and the Excel `_row` number; a `tables` row holds schema card, groups, version, `is_current`; a new version retires the old snapshot; money columns are `DECIMAL`, never float.
Build: `ingestion/snapshot.py`, `db/models.py` (`Table`), migration `0003`, worker step.

### 6.2 SQL guard — AI
Tests (unit, Hypothesis for bypass attempts): accepts a plain SELECT with aggregates; rejects multiple statements, DML/DDL, `read_*`, `COPY`, `ATTACH`, `INSTALL`, `LOAD`, pragmas, unknown tables, comments that hide a second statement; injects `LIMIT 1000`.
Build: `tools/sql/guard.py`.

### 6.3 DuckDB executor + ACL views — AI
Tests (integration): views exist only for permitted, current tables; `enable_external_access=false`; timeout stops a long query; row cap; result carries `_row` provenance; a forbidden table name fails.
Build: `tools/sql/views.py`, `tools/sql/executor.py`.

### 6.4 Schema context + SQL generation — AI
Tests (FakeLLM): prompt holds only permitted schema cards; the reply is parsed to `{sql, tables_used, explanation}`; a guard or execution error triggers one repair; a second error declines.
Build: `tools/sql/context.py`, `tools/sql/generate.py`.

### 6.5 Router — AI
Tests: heuristics (aggregation words in English/Hindi/Hinglish, detected code → LOOKUP); the model gives `{route, confidence, reason}`; low confidence → HYBRID; OUT_OF_SCOPE declines.
Build: `routing/router.py`.

### 6.6 Orchestration + `[SQL]` grounding — AI
Tests (fakes): AGGREGATE runs SQL then generates; HYBRID runs both; the prompt has a `SQL RESULT` block; the verifier accepts a number that is in the SQL result and rejects one that is not.
Build: `services/query_service.py` (replaces direct use of `AnswerService` in the API), `generation/prompt.py` and `generation/verify.py` extended.

### 6.7 Eval A4 + metrics — AI
Tests: routing accuracy and confusion matrix; SQL execution success; numeric match with tolerance; A4 pipeline and report.
Build: `eval/metrics/routing.py`, `eval/metrics/sql.py`, `eval/ablations.py` (A4), report columns.

## Interfaces
`guard(sql, allowed_views) -> GuardedSql`; `execute(guarded, connection) -> SqlResult(columns, rows, row_numbers)`; `route(question) -> Route`; `QueryService.answer(question, user) -> AnswerResult`.

## Security notes
- Never run model-written Python or pandas (ADR-0002). Only SELECT through the guard.
- DuckDB: `enable_external_access=false`, memory cap, 5 s timeout, per-request connection, views from Parquet the user may read.
- Spreadsheet cells are data. The schema context and the SQL result sit inside fenced blocks like sources.
- A table the user may not read has no view; the schema context does not list it either.

## Eval impact
The 7 aggregate and 2 hybrid questions become scored. Expected gain: exact numbers where Phase 5 had to decline.

## Decisions (round 1, grilled 2026-12-05; you accepted all recommendations)
1. New dependencies: `duckdb`, `sqlglot`. No `pyarrow` (DuckDB writes the Parquet). No LangGraph in Phase 6: a plain function; LangGraph comes in Phase 7 when tracing needs the graph.
2. Parquet snapshots live in `data/tables/<workbook id>/<table>.parquet`, next to the uploads.
3. Every view has a hidden `_row` column (Excel row number); the SQL result carries it.
4. Money columns are `DECIMAL(18,2)` in DuckDB, so sums are exact.
5. The model sees all permitted, current tables (the corpus is small).
6. The router has its own config key for the model; the default is the answer model.
7. The guard allows by view name only, not by column.
8. Hybrid questions: the SQL result and the retrieved sources go into one prompt.

## Done
- [ ] all acceptance criteria pass
- [ ] A4 report in `docs/eval-reports/`
- [ ] progress-tracker updated

## Known limit

DuckDB `memory_limit` does not cap every allocation (for example `list(range(...))` can exceed it). The time limit (`interrupt`) is the second guard. The memory test checks that the cap is set, not that it holds.
