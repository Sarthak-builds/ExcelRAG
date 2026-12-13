# ExcelRAG

Ask questions about Indian business spreadsheets (GST sales, inventory, ledgers). Get a cited answer, or a clear "I do not know". Hybrid search (BM25 + vectors + RRF + rerank), text-to-SQL for totals, a verifier that checks every number, and an eval harness that measures all of it.

## Why it is built this way
| Problem | Answer | Where |
|---|---|---|
| A sheet is not prose | one chunk = a group of rows with a header line, cited by Excel row | `features/ingest/chunking/` |
| Codes like `INV/24-25/0001` need exact match | BM25 (pg_search) + vectors, fused by RRF, reranked | `features/query/retrieval/` |
| "Total GST in March" is arithmetic | the model writes SQL; a guard checks it; DuckDB runs it | `features/query/sql/` (ADR-0002) |
| A wrong number is worse than no answer | verifier: every cited number must be in the cited source; else one retry, else decline | `features/query/generation/verify.py` |
| Users must not see each other's data | tenant + group filter inside every SQL query | `access/rule.py` |
| Models fail, cost money, see personal data | middleware stack: retry, fallback, budget, PII, review, guardrails | `llm/middleware/` (ADR-0008) |
| "Is it better?" | labelled eval, ablations A0–A4, failure stage per question, CI gate | `features/evaluate/eval/`, `docs/eval-reports/` |

Status: all phases (0–10) are built. Open items are listed in `context/progress-tracker.md`.

Metrics live only in `docs/eval-reports/`. This README quotes none.

## Run it
```
make setup && make synth        # data
make ui                         # the UI on http://127.0.0.1:5173 (landing page and pipeline explainer need no server)
make dev                        # Postgres + API + worker (Docker)
# live workspace (#/app/ask, #/app/files) needs the API and the worker
# model: ANTHROPIC_API_KEY, or LLM_PROVIDER=google + GOOGLE_API_KEY + LLM_MODEL=<gemini id> in .env
make test && make lint          # 700+ unit tests, ruff, mypy --strict
make eval                       # stub report; ABL=A0,A1,A2,A3,A4 for real runs; add --heldout for the held-out set
uv run --directory backend python -m excelrag.mcp_server   # MCP server (stdio, needs EXCELRAG_MCP_TOKEN; or --http)
```

## Map
- Query flow: two LangGraph graphs, drawn in [`docs/query-graph.md`](docs/query-graph.md) (`make graph`). Around them: thread memory and preferences, an optional plan step, and a read-only MCP server (ADR-0010).
- `backend/src/excelrag/` — one package per pipeline stage; layout in `context/architecture.md` §16.
- `frontend/` — three areas: landing page `#/`; live workspace `#/app/ask` and `#/app/files` (calls the API); pipeline explainer `#/pipeline/*` (recorded files only). Tokens in `context/design.md`.
- `context/` — spec per phase, ADRs, glossary, progress tracker. Start with `context/progress-tracker.md`.

## Rules that keep it clean
Single source of truth (settings in `core/config.py`, errors in `core/errors.py`, prices in `llm/pricing.toml`, the access filter in `access/rule.py`, the stage name in `retrieval/retriever.py`). One module = one concern. Imports point down only. Fakes, not mocks.
