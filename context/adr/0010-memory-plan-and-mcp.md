---
status: accepted
amends: 0009 (it listed conversation memory as out of scope)
---

# Thread memory, a bounded plan step and a read-only MCP server

## Decision
1. **Short-term memory:** the LangGraph Postgres checkpointer, in the same database. One `thread_id` per conversation. The thread belongs to one (tenant, user); the API checks it against the JWT.
2. **Long-term memory:** a LangGraph Store, namespace `(tenant, user)`. It holds only preferences the user states. No data facts, no source text.
3. **Plan (chain of thought):** one structured `plan` field, produced before SQL or search, for HYBRID and AGGREGATE only. It goes to the trace. It is never shown as the answer and never a source. The verifier is unchanged.
4. **MCP:** a server only, with read-only tools (`search_rows`, `run_sql`, `list_workbooks`, `get_schema`). Same JWT identity, same access filter, same SQL guard. No MCP client.
5. **Retention:** threads expire after 30 days; the user can delete a thread.

## Reasons
Follow-up questions ("and for April?") are the normal way people use a data assistant. The checkpointer is the standard LangGraph answer and uses the database we already run. The plan step is cheap to test with an ablation (A5). A read-only MCP server shows the tool protocol without breaking CLAUDE.md §10 (no tool with side effects).

## Limits
- `langgraph` and `mcp` types stay in `orchestration/` and `mcp_server/`.
- A restricted row-group never enters memory: memory keeps the question, the answer and its citations only.
- Memory text goes through the PII middleware before it is saved.
- The plan is not evidence. A number that only appears in the plan fails the verifier.

## Considered
- SQLite checkpointer: fine for dev, but a second store to run and to secure. Rejected for production.
- A separate planner call: easier to eval alone, but one more call per question. Kept as the fallback if A5 shows the single field is weak.
- MCP client with outside tools: adds side-effect and injection risk. Rejected.

## Consequences
New dependencies (need approval): `langgraph-checkpoint-postgres`, `mcp`. A migration is not needed for LangGraph tables (`setup()` creates them), but the deploy step must run it.
