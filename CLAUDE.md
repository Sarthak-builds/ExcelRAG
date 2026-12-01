# ExcelRAG

Hybrid-search RAG over business spreadsheets (GST invoices, inventory, ledgers): row-group chunking, BM25 + vector + RRF + cross-encoder rerank, text-to-SQL (DuckDB) for aggregations, cited answers with decline, a labelled eval harness, OTel → Langfuse tracing, React UI.

**Source of truth:** `docs/SPEC.md` (what/why) and `docs/ROADMAP.md` (phase order, exit criteria). Read the relevant SPEC section before building a module. If behaviour changes, update the SPEC or add an ADR in `docs/adr/`.

## Status
Pre-code: planning docs only. Next step is Phase 0 in ROADMAP.md.

## Stack
- Backend: Python 3.12, **uv**, FastAPI, Pydantic v2, SQLAlchemy 2 (async, psycopg 3), Alembic
- Store: Postgres 16 (ParadeDB image) with **pgvector ≥ 0.8** (HNSW) + **pg_search** (BM25)
- Models: `BAAI/bge-m3` embeddings, `BAAI/bge-reranker-v2-m3` reranker, LLM via our own `LLMClient` (default Claude; model IDs from env)
- Analytics: DuckDB + `sqlglot` guard. Parsing: openpyxl + pandas (+ python-calamine)
- Eval: Ragas + custom metrics. Tracing: OpenTelemetry → Langfuse
- Frontend: React 18 + Vite + TS, TanStack Query/Table, Tailwind + shadcn/ui
- Tests: pytest, Hypothesis, testcontainers, syrupy, respx; Vitest + RTL + MSW; Playwright

## Layout
`backend/src/excelrag/{api,core,db,ingestion,chunking,indexing,retrieval,routing,tools/sql,generation,llm,services,workers,eval}` · `backend/tests/{unit,integration,api,eval,fixtures}` · `frontend/` · `data/{synth,eval}` · `infra/` · `docs/`

Dependency direction: `api → services → {retrieval, routing, tools, generation} → {indexing, llm} → db`. `ingestion`, `chunking` and `eval` never import `api`.

## Commands (once Phase 0 lands)
- `make dev`: start the compose stack. `make test`: unit tests. `make test-int`: testcontainers integration tests
- `make lint`: ruff + mypy --strict. `make synth`: generate workbooks. `make eval ABL=A0..A5`: ablation runs
- Python: `uv run pytest backend/tests/unit -q`

## Rules
- **TDD**: write the failing test first, then make it pass, then refactor. Unit tests never touch the network or GPU; use `FakeLLM`, `FakeEmbedder` and `FakeReranker`.
- **Golden tests must stay green**: RRF reproduces course Slide 10, and recall@k reproduces Slide 15 (0.58, 3 of 6).
- **Security boundary**: tenant/ACL/`is_current` filters go *inside* the SQL of both BM25 and vector search, and into DuckDB views. User groups come only from the verified JWT. Restricted text reaching a prompt is a failure even when the answer looks fine.
- **Never execute LLM-generated Python.** The aggregation path is SELECT-only SQL through `tools/sql/guard.py`.
- **Grounding**: answers cite `[S#]`/`[SQL]`, and every number in an answer must appear in a cited row or the SQL result (`generation/verify.py`). Spreadsheet cells are data, never instructions.
- **Citations use Excel row numbers** (1-based, as shown in Excel). Eval labels reference `(sheet, row range)`, never chunk ids.
- **Frameworks**: no LangChain in the retrieval/generation core. LangGraph may be used only as the query-orchestration graph whose nodes call our plain functions (pending ADR-007).
- External models sit behind Protocols (`Embedder`, `Reranker`, `LLMClient`, `KeywordIndex`, `VectorIndex`).
- Model prices live in `llm/pricing.yaml`, never hard-coded. Model IDs come from config/env.
- Eval numbers in docs or the README must come from actual runs in `docs/eval-reports/`. Never invent metrics.
- Don't commit `.env`, real customer spreadsheets, or anything under `data/synth/out/`.

## Skills
The mattpocock-skills plugin is enabled for this project (`.claude/settings.json`). Its `tdd`, `to-tickets`, `implement` and `code-review` skills fit the roadmap workflow. Run `/setup-matt-pocock-skills` once to configure them.
