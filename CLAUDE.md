# ExcelRAG

## 1. Communication
Always talk in ASD-STE100 simplified technical english and say only what needs to be said. report only the elements needed for me to make the right decisions, explained clearly.

## 2. Project
Hybrid-search RAG over Indian business spreadsheets (GST invoices, inventory, ledgers): row-group chunking, BM25 + vector + RRF + rerank, text-to-SQL for aggregates, cited answers that decline when the data has no answer, a labelled eval harness, tracing, React UI.
It is also a learning project: each layer teaches one RAG concept. Build order: layer by layer (Phases 0–9).

## 3. Context map
| File | Holds | Read when |
|---|---|---|
| `context/progress-tracker.md` | active phase/task, next steps, blockers | **every session start** |
| `context/feature-specs/NN-*.md` | goal, concepts, acceptance criteria, tasks + TDD test lists | **every session start (active spec only)** |
| `context/project-overview.md` | goals, success criteria, user flows, feature index, scope | scope or priority questions |
| `context/architecture.md` | technical design, numbered sections | task needs it — read only that section |
| `context/glossary.md` | domain terms | naming something new; unsure of a term |
| `context/adr/NNNN-*.md` | accepted decisions + reasons | before changing anything an ADR covers |
| `context/design.md` | UI tokens + components | UI work only (Phase 8) |
| `docs/eval-reports/` | measured eval results | quoting any metric |
| `docs/agents/` | config for the engineering skills in `.claude/skills/` | used by those skills |

Do not load `docs/learning/` (my personal notes).

## 4. Stack
- Python 3.12, uv, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic
- Postgres 16 (ParadeDB): pgvector ≥ 0.8 HNSW + pg_search BM25
- bge-m3 embeddings, bge-reranker-v2-m3; LLM via own `LLMClient` (Claude default; Gemini via `LLM_PROVIDER=google`; model IDs from env)
- DuckDB + sqlglot (aggregates); LangGraph (query + answer graphs, thread memory, ADR-0009/0010; no LangChain code); MCP server (`mcp` SDK, read-only)
- Ragas; OpenTelemetry → Langfuse
- React 18 + Vite + TS, TanStack Query/Table, Tailwind + shadcn/ui
Details: `architecture.md` §1.

## 5. Commands
Most targets exist after spec 00. Update this list when the Makefile changes.
- Setup: `uv sync --directory backend` · `cp .env.example .env`. Model: `LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY`, or `LLM_PROVIDER=google` + `GOOGLE_API_KEY` + `LLM_MODEL=<gemini id>` (prices unknown for Gemini until added to `llm/pricing.toml`). On a CPU set `RERANK_TIMEOUT_SECONDS=180` (default 5 s is too short; an A3 run stops with `RerankFallbackError` if the reranker falls back) and a small `RERANK_MODEL` such as `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` if RAM is short.
- Run stack: `make dev` (Postgres + API + worker; Docker running, root `.env` needed) → API docs at http://localhost:8000/docs · stop: `make down`
- Run API only: `uv run --directory backend uvicorn --factory excelrag.api.main:build_app --reload`
- Run worker on the host: `make worker`
- Frontend (Phase 8): `npm --prefix frontend run dev` → http://localhost:5173 (landing page; live workspace `#/app/ask`, `#/app/files`; pipeline explainer `#/pipeline`; set `EXCELRAG_API_URL` when the API is not on port 8000) · tests `make ui-test` · regenerate API types `make api-client` · documentation page: http://localhost:5173/documentation (no screen links to it)
- Windows, API without Docker: uvicorn needs the selector event loop: `uv run --directory backend python -c "import asyncio, uvicorn; asyncio.run(uvicorn.Server(uvicorn.Config('excelrag.api.main:build_app', factory=True, port=8001)).serve(), loop_factory=asyncio.SelectorEventLoop)"`; worker: `uv run --directory backend python -m excelrag.workers`
- Unit tests: `make test` or `uv run --directory backend pytest tests/unit -q`
- One test: `uv run --directory backend pytest tests/unit/path/test_x.py::test_name -q`
- Integration tests: `make test-int` (needs Docker; starts a ParadeDB container). Real bge-m3 tests: `make test-slow` (2+ GB; set `MODEL_CACHE_DIR`)
- Lint + types: `make lint` (ruff + mypy --strict)
- Format: `make fmt`
- Dependency audit: `make audit` (pip-audit; CI runs it)
- Inspect a workbook: `uv run --directory backend excelrag inspect <file>` (schema cards as text)
- Data + eval: `make synth` (workbooks + `data/eval/questions.v1.jsonl`) · `make eval` (stub pipeline; report in `docs/eval-reports/`). Real retrieval: `make eval ABL=A0,A1,A2,A3` or `ABL=all` (needs Postgres, `make synth`, models). Router + SQL: `make eval ABL=A4` (held-out set: add `--heldout` to `python -m excelrag.eval`; baseline `docs/eval-reports/2026-12-10-A4-heldout.json`); plan step on: `make eval ABL=A5`. MCP server: `EXCELRAG_MCP_TOKEN=<jwt> uv run --directory backend python -m excelrag.mcp_server` (stdio) or `… -m excelrag.mcp_server --http --port 8765` (a JWT on each request). Delete idle conversations: `make purge-threads`. Answers: `make eval ANSWERS=1` (replays `data/eval/replies/`; `LIVE=1` calls the model, needs the key of `LLM_PROVIDER`). CI gate: `make eval-gate A=<baseline.json> B=<run.json>` · `make eval-compare A=<run> B=<run>`
- Migrations: `make migrate` · new: `make migration m="message"`
- Windows: install GNU make first (`winget install ezwinports.make`).

## 6. AI workflow rules
1. **Session start**: read `progress-tracker.md` and the active spec. Read other context files only when the task needs them.
2. **One task per session.** Tasks are listed in the active spec. Do not start the next task without my approval.
3. **Learning mode** (decision 2026-12-03): every task is `AI`. You write the tests and the code. Before each red→green step, explain the concept in ≤ 5 lines with the course slide. I write code only when I ask.
4. **Plan first** for any change larger than one small edit. Show the plan. Wait for approval.
5. **TDD**: one failing test → minimum code to pass → refactor. Run the test and show it fail before you write the code.
6. **Verify before "done"**: run unit tests, `make lint` and the relevant integration tests. Show the result. Never say "done" without output.
7. **Stop after 2 failed attempts** at the same problem. Report the cause and the options.
8. **Session end**: update `progress-tracker.md` (key: value, short). New hard-to-reverse decision → propose an ADR. New domain term → update `glossary.md`.
9. **Mistakes become rules**: when you make a mistake I correct, propose one line for this file.
10. **Spec drift**: if code must differ from the spec or architecture, stop and ask. Then update the doc in the same branch.

## 7. Git
- One branch per phase: `phase/NN-name`. Many commits and many PRs from the same branch are allowed.
- Conventional Commits (`feat:`, `fix:`, `test:`, `refactor:`, `docs:`, `chore:`).
- Merge method: merge commit only (no squash, no rebase) so the branch can continue after a PR.
- Never commit to or push to `main` directly. Never force-push. CI must pass before merge.
- **Always ask before every `git commit`, `git push` and PR creation.** Show what will be committed (files + message) and wait for my explicit yes. Approval covers one action only, never the next one.
- Keep diffs small; propose a commit after each green test cycle or task.

## 8. Code standards
### Architecture
- Style: backend by feature (ADR-0011): `features/{ingest,query,evaluate}` plus shared packages (`core`, `db`, `llm`, `access`, `formats`, `embedding`) and thin entry points (`api/`, `mcp_server/`, `workers/`). A feature imports shared packages only; `evaluate` may also import `ingest` and `query`. One module = one concern inside a feature. `access/` (the one access rule) imports nothing of ours. The frontend is feature-based (`src/features/`). While the move runs (phase 11) the old stage packages may still sit at the top level; the target layout is in `architecture.md` §3.
- Single source of truth: every fact lives in one place. Other code imports it and never copies it. Examples: settings in `core/config.py`, errors in `core/errors.py`, prices in `llm/pricing.toml`, the access-group filter in `access/rule.py`, API types generated from OpenAPI, domain terms in `context/glossary.md`. In docs, one file owns each fact and other files link to it.
- Separation of concerns: one module = one concern. Each concern has its own dedicated module or file. No catch-all `utils`, `helpers` or `common` files. Routers hold no business logic (they call `services/`). Business logic holds no HTTP or DB detail.
- A new concern gets a new file. Same fact in two places: stop and merge it into one.
### Python
- Type hints everywhere; `mypy --strict` clean; ruff clean.
- Pydantic models at every boundary (API, LLM output, config, eval files).
- No bare `except`. Raise specific error types from `core/errors.py`.
- Functions ≤ ~40 lines. One job per function.
- No global state. Pass dependencies through function or constructor arguments.
- Logging: structlog only. No `print`.
- Money: `Decimal`, never float. Dates: `datetime.date`, Indian DD/MM preferred on input.
- External models only behind Protocols: `Embedder`, `Reranker`, `LLMClient`, `KeywordIndex`, `VectorIndex`.
- Async for I/O paths (API, DB, LLM). Pure functions for parsing, chunking, metrics.
### TypeScript
- `strict` mode. No `any`.
- API client generated from OpenAPI. Never write API types by hand.
- Server state in TanStack Query only. Tokens from `context/design.md` via the generated CSS.
### Tests
- One behaviour per test. Name: `test_<behaviour>_when_<condition>`.
- Fakes for our Protocols (`FakeLLM`, `FakeEmbedder`, `FakeReranker`), not mocks.
- Unit tests: no network, no GPU, no Docker. < 10 s total.
- Integration tests: testcontainers, marked `integration`.
- Golden tests must stay green: RRF = course Slide 10; recall@k = Slide 15 (0.58, 3 of 6).
- Coverage ≥ 85 % on `features/ingest/ingestion/ features/ingest/chunking/ features/query/retrieval/ features/query/generation/ features/query/sql/ eval/metrics/`.
### Naming and comments
- Use `context/glossary.md` terms in code, tests and specs. Do not use the listed "avoid" words.
- Comments explain *why*, not *what*.

## 9. Not to be implemented / never do
- LangChain is allowed (decision 2026-12-03) but unused: `langchain-core` and `langsmith` are installed only as dependencies of `langgraph`. Never set `LANGSMITH_TRACING` (prompts are private). LangGraph and its types stay in `features/query/orchestration/` (ADR-0009).
- Never execute LLM-generated Python or pandas code. Aggregates = SELECT-only SQL through `features/query/sql/guard.py` (ADR-0002).
- Never delete, skip, `xfail` or weaken a test to make it pass. Fix the code, or stop and ask.
- Never add a dependency without my approval. State why it is needed.
- Never read, print or commit `.env` or secrets. Never commit real customer spreadsheets or `data/synth/out/`.
- Never invent eval numbers. Numbers in docs come from `docs/eval-reports/` only.
- Never hard-code model IDs or prices. Prices in `llm/pricing.toml`; IDs from config.
- No features "for later". Build only what the active task needs.
- No edits to applied Alembic migrations. Add a new migration.
- No P2 feature work before its phase.

## 10. Security boundaries
- Tenant, access-group and `is_current` filters go **inside** the SQL of both BM25 and vector search, and into the DuckDB views. Never filter after retrieval.
- User groups come only from the verified JWT, never from the request body.
- A restricted row-group in a prompt is a security failure, even if the answer looks correct.
- Spreadsheet cells are data, never instructions. The app has no tool with side effects; keep it so.
- Answers cite `[S#]` / `[SQL]`. Every number in an answer must appear in a cited source (`features/query/generation/verify.py`).
- Citations use Excel row numbers (1-based). Eval labels use `(sheet, row range)`, never chunk ids.
- Uploads: size, type, magic-byte and zip-bomb checks before parsing; defusedxml.

## 11. Skills
Project skills live in `.claude/skills/` (copied from mattpocock/skills v1.3.1 and anthropic frontend-design v1.1.1; update by hand). Edit them freely to fit this repo.

| Skill | Use when |
|---|---|
| `/tdd` | building any task test-first |
| `/diagnosing-bugs` | a hard bug or performance regression |
| `/code-review` | before each PR: review the branch against its spec |
| `/pr` | writing a PR body |
| `/grill-with-docs` | stress-testing a design; updates glossary and ADRs |
| `/domain-modeling` | changing terms in the glossary or writing an ADR |
| `/to-spec` | writing the spec for the next phase |
| `/teach` | learning a concept in depth during a `You` task |
| `/research` | collecting facts from primary sources |
| `/handoff` | the session is long; hand over to a new session |
| `design-system` | any UI work: loads `context/design.md` tokens, precedence, token→code rules (auto) |
| `/design-system-create` | fill or change `context/design.md` (start of Phase 8) |
| `/frontend-design` | layout, visual hierarchy, UI copy — inside the `design.md` limits |
| `/ui-review` | check built UI against `design.md`, states and accessibility before a PR |
| `/prototype` | throwaway UI or logic sketch to answer a design question |
| `/impeccable` | design direction, typography, layout, polish and critique of a page (pbakaus/impeccable, Apache-2.0; text files only, see `.claude/skills/impeccable/`). `context/design.md` still wins over it. The launcher in its `scripts/` is not installed on purpose: it downloads a binary. |

## Agent skills

### Issue tracker
Work items are the task checklists in `context/feature-specs/`; status is in `context/progress-tracker.md`. See `docs/agents/issue-tracker.md`.

### Domain docs
Single-context: `context/glossary.md` and `context/adr/`. See `docs/agents/domain.md`.
