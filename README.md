# ExcelRAG

Ask questions about Indian business spreadsheets (GST sales, inventory, ledgers). Get a cited answer, or a clear "I do not know". Hybrid search (BM25 + vectors + RRF + rerank), text-to-SQL for totals, a verifier that checks every number, and an eval harness that measures all of it.

**Site:** <https://excelrag.vercel.app> (the live workspace answers only while the demo server is running)

## Results

Measured on synthetic workbooks. The test sets are small, so read these as a sanity check and not as a benchmark.

**Held-out set: 36 questions, one live run, no tuning afterwards** ([report](docs/eval-reports/2026-12-10-A4-heldout.md), answers from `gemini-3.5-flash-lite`)

| Measure | Result |
|---|---|
| Correct answers | 26 of 29 |
| Questions it should decline | all declined (recall 1.00, precision 0.88) |
| Data shown to a user without access | 0 cases |
| SQL queries that ran correctly | 14 of 15 |
| Questions sent to the right route | 0.89 |
| **Weakest spot: questions that need several rows** | **recall@5 of 0.32 on 4 questions** |

**What each retrieval step adds: 30-question development set**, 19 scored for retrieval, averages computed from the per-question tables

| Setup | recall@5 | MRR |
|---|---|---|
| [A0](docs/eval-reports/2026-12-09-A0.md): fixed-size chunks, vectors only, no filters | 0.75 | 0.56 |
| [A1](docs/eval-reports/2026-12-09-A1.md): row-group chunks with headers | 0.53 | 0.42 |
| [A2](docs/eval-reports/2026-12-09-A2.md): A1 plus BM25 and rank fusion | 0.79 | 0.57 |
| [A3](docs/eval-reports/2026-12-09-A3.md): A2 plus reranking | **0.90** | **0.89** |

Row-group chunks alone did worse than the simple baseline. They paid off only with keyword search and reranking.

**Known problem:** the router misses some phrasings of "find all rows where...", such as "fewer than" and the Hindi word "zyada". Those questions go to search instead of SQL and come back incomplete.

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

Every number above comes from a report in `docs/eval-reports/`.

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

## Run it locally (Docker)
The live workspace (upload and ask) needs Docker for Postgres (ParadeDB: `pgvector` + `pg_search`). The landing page and the pipeline explainer need no Docker: `npm --prefix frontend run dev`.

1. `cp .env.example .env`. Set `POSTGRES_PASSWORD` (letters and digits) and the same password in `DATABASE_URL`. Pick one model provider in the "Answer model" lines (Claude or Gemini). Never commit `.env`.
2. `make dev`. The first start builds the image and downloads the bge-m3 model (2+ GB) into a Docker volume: allow several minutes. The API listens on http://127.0.0.1:8000 (`API_PORT` in `.env` changes it).
3. In a second terminal: `npm --prefix frontend ci` then `npm --prefix frontend run dev`. Open http://localhost:5173. When `API_PORT` is not 8000, start it with `EXCELRAG_API_URL=http://127.0.0.1:<port>`.
4. Go to **Files**, upload a workbook (`make synth` makes synthetic ones in `data/synth/out/`), wait for status `ready`, then ask in **Ask**.
5. Stop with `make down`. Your data stays in Docker volumes. With Docker off, the workspace shows "The API is not running" and the other screens still work.

`ENV=dev` turns on the dev login (`POST /v1/dev/token`): anyone who can reach the API can sign in as any user. Keep the API on `127.0.0.1` and never expose it to the internet.

## Put the site online
The Vercel site calls `/v1/*`. This chain carries those calls to your PC while Docker runs: Vercel rewrite, a free Cloudflare Worker (a stable address), a quick tunnel (new address on each start), the API. When Docker is off, the Worker answers "offline" and the site shows its offline message.

1. Deploy the Worker once (free account): in `infra/cloudflare`, run `npx wrangler login`, `npx wrangler kv namespace create TUNNEL` (paste the id into `wrangler.toml`), `npx wrangler secret put REGISTER_SECRET`, `npx wrangler deploy`. Run the tests with `node --test infra/cloudflare/worker.test.mjs`.
2. In `.env`, set `DEMO_MODE=true`, `JWT_SECRET`, `DEMO_LOGIN_LIMIT_PER_MINUTE=60`, `WORKER_URL` and `REGISTER_SECRET` (same value as step 1). Demo mode turns uploads off, so the public cannot put files on your PC. Without it the login lets anyone sign in as any user.
3. In `frontend/vercel.json`, add the rewrite `{ "source": "/v1/:path*", "destination": "<WORKER_URL>/v1/:path*" }` and deploy the frontend.
4. `docker compose --env-file .env -f infra/docker-compose.yml up -d`. The `tunnel` service starts with the stack and registers itself. Your PC, Docker and the tunnel must stay on for the site to answer.

## Map
- Query flow: two LangGraph graphs, drawn in [`docs/query-graph.md`](docs/query-graph.md) (`make graph`). Around them: thread memory and preferences, an optional plan step, and a read-only MCP server (ADR-0010).
- `backend/src/excelrag/` — one package per pipeline stage; layout in `context/architecture.md` §16.
- `frontend/` — three areas: landing page `#/` (with a beta waitlist form that posts to Supabase; setup in `infra/supabase/waitlist.sql`, env names in `frontend/.env.example`); live workspace `#/app/ask` and `#/app/files` (calls the API); pipeline explainer `#/pipeline/*` (recorded files only). Tokens in `context/design.md`.
- `context/` — spec per phase, ADRs, glossary, progress tracker. Start with `context/progress-tracker.md`.

## Rules that keep it clean
Single source of truth (settings in `core/config.py`, errors in `core/errors.py`, prices in `llm/pricing.toml`, the access filter in `access/rule.py`, the stage name in `retrieval/retriever.py`). One module = one concern. Imports point down only. Fakes, not mocks.

## Licence

[MIT](LICENSE). Bundled agent skills in `.claude/skills/` keep their own licences.
