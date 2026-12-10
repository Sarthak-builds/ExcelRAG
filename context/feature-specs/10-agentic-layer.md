# Spec 10: Agentic layer (memory, reasoning plan, MCP server)

Status: BUILT (2026-12-09), ADR-0010 accepted. Note 2026-12-10: the SQL guard now allows one function of our own, `is_valid_gstin` (ADR-0002 amendment), so GSTIN checksum questions can be answered; `run_sql` still goes through `tools/sql/guard.py`. Open: the two integration tests (thread survives a restart; purge in Postgres) are written but not run (Docker was off); the follow-up eval set is not written; A5 ran on 2026-12-09 (report in `docs/eval-reports/`); the follow-up eval needs labelled follow-up questions. On Windows, run the API in Docker or with `--reload` (psycopg async needs the selector event loop).

Goal: a user can talk to ExcelRAG over many turns, the system plans before it answers a hard question, and other AI clients can use our read-only search and SQL tools through MCP. The decline rule and the verifier do not change.

## Concepts
Checkpointer and thread, short-term vs long-term memory, plan-then-act (reasoning), tool protocol (MCP), tool scoping and least privilege. Slide: agents.

## Acceptance criteria
- Same `thread_id` = the follow-up question is answered with the earlier turns in context ("and for April?"). A new thread has no memory of the old one.
- Memory is scoped by tenant and user. User A can never read the thread or memories of user B (test).
- A restricted row-group never enters memory text. Memory stores the question, the answer and its citations, never raw source text.
- The reasoning plan is short, structured and not shown as the answer. The verifier still checks every number against a cited source; the plan is never a source.
- The MCP server exposes read-only tools only. It takes the same JWT identity as the API. No upload, no delete, no write (CLAUDE.md §10).
- `langgraph` / MCP types stay in `orchestration/` and `mcp_server/`. Imports point down only.
- Eval: ablation A5 compares "no plan" vs "plan" on the labelled set and on follow-up questions. Numbers go in `docs/eval-reports/` only.

## Tasks (all AI)
### 10.1 Short-term memory (thread checkpoints)
Build: LangGraph Postgres checkpointer, `thread_id` in the API (`POST /query` takes an optional `thread_id`; the server creates one if absent). The state keeps the last N turns; older turns are summarised by one LLM call (middleware stays the same).
Tests: follow-up resolves the earlier subject; two threads stay apart; user B gets 404 on user A's thread; a thread survives a process restart (integration, testcontainers).

### 10.2 Query rewrite for follow-ups
A node before `route` turns "and for April?" into a full question using the thread history. It runs only when the thread has history.
Tests: no history = node skipped; the rewritten question is the one that is routed and searched; the original is kept for the UI.

### 10.3 Long-term memory (small, explicit)
Build: LangGraph Store, namespace `(tenant, user)`. It keeps only user settings the user states or confirms (for example "my financial year starts in April", default workbook). No facts about data.
Tests: a stated preference is saved and used in a new thread; the user can list and delete memories; PII mode `redact` applies before saving.

### 10.4 Reasoning plan (chain of thought, bounded)
Build: for HYBRID and AGGREGATE only, one structured step `plan` before SQL/search: which tables or sheets, which filters, which steps. The plan is stored in the trace, not in the answer. Reasoning text from the model is never shown as a source.
Tests: plan failure falls back to the no-plan path; plan never contains a number that is then cited; tracing span `plan` exists.

### 10.5 MCP server (read-only)
Build: `mcp_server/` with tools `search_rows(question)`, `run_sql(question)`, `list_workbooks()`, `get_schema(workbook)`. Each tool calls the same service functions as the API, with the same access filter. Transport: stdio (the caller named by a JWT in `EXCELRAG_MCP_TOKEN`) and streamable HTTP (`--http`, a JWT on every request). Both read the caller again on every tool call, so an expired token stops the session.
Tests: a tool call with a user's token returns only that user's groups; `run_sql` still goes through `tools/sql/guard.py`; no tool changes data.

### 10.6 UI and docs
Ask screen keeps a thread (history list, "new thread"). `/documentation` adds the memory and plan stages. Architecture §, glossary (thread, checkpoint, plan, MCP), ADR-0010, tracker.

## Decisions (taken 2026-12-09, ADR-0010)
1. Memory store: Postgres checkpointer in the same database.
2. Plan format: a separate small call before SQL (`routing/plan.py`), off by default (`PLAN_ENABLED`) until A5 is measured. The first plan said "one field in the model output"; a separate call is easier to switch off and to ablate.
3. MCP scope: server only.
4. Retention: a delete endpoint, and `excelrag purge-threads` (`make purge-threads`) deletes threads idle longer than `THREAD_TTL_DAYS` (30). Run it daily.

## Out of scope
An open agent loop where the model picks any tool without limit; write tools; MCP client; cross-user memory; storing source text in memory.

## Security notes
Memory is user data: scope by tenant and user, delete on request, never log question text. Thread ids are random and checked against the JWT user. Tool results from MCP are data, never instructions.

## Eval impact
A5 = plan on/off; plus a small follow-up set (new labelled questions, with the thread given). Do not quote a result before `make eval` writes it.
