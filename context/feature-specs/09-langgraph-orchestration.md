# Spec 09: LangGraph orchestration

Goal: the query flow runs as LangGraph graphs (ADR-0009). Behaviour does not change: the existing tests of `QueryService` and `AnswerService` stay green. One deliberate change: τ (off by default) also applies on the query path, to row-groups only, and never when a SQL result is present.

## Concepts
State graph, node, conditional edge, parallel branches and join, subgraph, loop as an edge. Slide: orchestration.

## Acceptance criteria
- `answer_graph` and `query_graph` exist in `orchestration/`; `QueryService.answer` and `AnswerService.answer_from_sources` call them.
- The retry rule (2 attempts) exists in one place: an edge of `answer_graph`.
- HYBRID runs retrieve and sql at the same time.
- No import of `langgraph` or `langchain_core` outside `orchestration/`.
- Spans are the same as before (the functions the nodes call open them; see 9.3).
- `make graph` writes `docs/query-graph.md` (Mermaid).

## Tasks (all AI)
### 9.1 `QueryState` + `answer_graph`
Tests: a verify pass ends in `result`; one fail then pass regenerates once and adds the failures to the prompt; two fails decline `verification_failed`; `LLMError` declines `model_unavailable`; guardrail error declines `blocked`; no sources declines `no_sources`; score below τ declines `low_score`.
Build: `orchestration/state.py`, `orchestration/answer_graph.py` (nodes + edges), `generation/attempt.py`; delete the `for` loop from `AnswerService`.

### 9.2 `query_graph`
Tests: LOOKUP never calls sql; AGGREGATE never searches; HYBRID calls both; OUT_OF_SCOPE declines with no search; SQL failure in HYBRID continues with rows; SQL failure in AGGREGATE declines `sql_failed` or `no_tables`; the user's filter reaches search and tables lookup.
Build: `orchestration/query_graph.py` (nodes + edges), `tools/sql/source.py`; `QueryService` builds the graph once and maps the final state to `QueryOutcome`.

### 9.3 Tracing
The functions the nodes call already open the spans (`route`, `retrieve.*`, `sql.*`, `llm.generate`, `verify`); `QueryService` keeps the root `query` span. The graph adds no span of its own and no wrapper.
Tests: the existing `test_query_tracing.py` stays green. Two old tests changed only in how they build the service (a `router` and a `replies` argument instead of private-field edits).

### 9.4 Diagram + docs
Tests: `make graph` output contains every node name.
Build: `orchestration/diagram.py`, Makefile target `graph`, `docs/query-graph.md`, README link.

### 9.5 Clean up
`SummarisingLLM` removed (no multi-turn input; "for later"). Stale docs: listed in the tracker; nothing deleted without approval.

## Out of scope
Conversation memory (Postgres checkpointer), a rewrite node, any LangChain class, LangSmith.

## Security notes
`LANGSMITH_TRACING` stays unset. Nodes never filter after retrieval. A node never logs question text.

## Eval impact
None expected: the same questions give the same stages. Check by running the stub eval and the unit tests before and after.
