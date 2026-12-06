---
status: accepted
supersedes: 0003 (it said the same for LangGraph; this ADR makes it real and records the limits)
---

# LangGraph runs the query flow; we write no LangChain code

The query flow is two LangGraph state graphs in `orchestration/`:
- `answer_graph`: assemble → generate → verify → (retry once | decline). It owns the retry loop.
- `query_graph`: route → {retrieve, sql in parallel} → join → `answer_graph` (as a subgraph) → result, with decline exits.

Reasons: the flow has real graph shape (branches, a join, a loop). A graph makes it visible, testable per node, and the retry rule lives in one edge. It is also the standard orchestration tool in AI-engineer work, and this project must show it.

## Limits
- Nodes are thin async functions that call our own services (`retrieval/`, `routing/`, `tools/sql/`, `generation/`). No business logic in a node.
- Nothing outside `orchestration/` imports `langgraph` or `langchain_core`. The public result stays `QueryOutcome`.
- We import no LangChain class. `langchain-core` and `langsmith` come in as dependencies of `langgraph`. `langsmith` sends data only when `LANGSMITH_TRACING` is set; it must stay unset (prompts are private). Spans stay in our own `Tracing` wrapper.
- Security filters stay in our SQL (CLAUDE.md §10). No node filters after retrieval.
- No conversation memory yet. When it comes (a Postgres checkpointer) it is its own task and own approval.

## Considered
- Plain function (the code before this ADR): simple, but the loop and the branches are hidden in Python control flow, and the project would show no orchestration skill. Rejected by the owner.
- LangChain chains and retrievers: we own every part they give. Rejected (ADR-0005 stays as permission only).

## Consequences
- ADR-0003 is superseded; ADR-0005's "LangChain allowed" is unused for now.
- `QueryService` and `AnswerService` keep their public methods; only their bodies call the graphs.
