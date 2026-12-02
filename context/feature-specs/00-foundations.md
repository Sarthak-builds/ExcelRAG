# 00 — Foundations

- status: built (2026-12-03); PR #6 to merge
- branch: `phase/00-foundations`
- arch: `architecture.md` §1, §3, §16, §17

## Goal
A repo skeleton that builds, lints, type-checks and tests in CI, and a local stack (Postgres with pgvector + pg_search) that boots with one command.

## Concepts
- Two paths of a RAG system: indexing path and query path (Slide 3) → `backend/src/excelrag/` package layout.
- Test doubles for models (fakes, not mocks) → `llm/fake.py`, `indexing/embedder.py` fakes.
- Why one database for vectors + BM25 + filters (Slide 8 tip, ADR-0001) → spike task 0.3.

## Scope
- In: uv project, package layout, config, logging, OTel bootstrap (console exporter), compose stack, Makefile, CI, pre-commit, fakes, `/healthz`.
- Out: integration and end-to-end tests (unit tests only until the user re-enables them; spike 0.3 stays a manual script, not a test); any RAG logic; frontend (Phase 8); Langfuse (Phase 7); Alembic + `make migrate` (Phase 2, first table); `testcontainers` (Phase 3); `hypothesis` (first property test).

## Decisions (grill 2026-12-02)
- Packages: only what Phase 0 uses — `core/ api/ db/ llm/ indexing/ retrieval/ workers/`. Each later phase adds its own.
- Settings: `DATABASE_URL` required; `ENV`, `LOG_LEVEL` optional with defaults. No LLM keys or model IDs before Phase 5.
- Worker: async heartbeat loop (structlog), clean stop on SIGTERM/cancel. Real queue in Phase 2.
- Tooling: GNU make installed on Windows; one Makefile for local and CI. Python 3.12 pinned by uv (`.python-version`).
- Approved deps — runtime: fastapi, uvicorn[standard], pydantic-settings, structlog, sqlalchemy[asyncio], psycopg[binary], opentelemetry-sdk, opentelemetry-instrumentation-fastapi. Dev: pytest, pytest-asyncio, httpx, ruff, mypy, pre-commit, pip-audit. Spike group only: numpy.
- Task order: 0.1 → 0.5 → 0.4 → 0.2 → 0.3 (CI guards every later PR; spike needs the stack).
- CI (0.5, grill 2026-12-03): runs the Makefile targets; triggers = PR to `main` + push to `phase/**`; `permissions: contents: read`; `concurrency` cancels older runs; ubuntu-latest + Python from `backend/.python-version`; every action pinned by commit SHA; gitleaks scans full history; pip-audit fails on any known vulnerability (ignore one ID only with a written reason); no coverage gate until Phase 2; no integration job until Phase 3. Required-check rule on `main` = a GitHub setting, set by the user.

## Acceptance criteria
- Given a fresh clone, when I run `make dev`, then Postgres, API and worker start and `GET /healthz` returns 200.
- Given the repo, when CI runs, then ruff, mypy --strict and pytest unit all pass.
- Given the spike script, when it runs against the compose DB, then one SQL query returns BM25 + vector results with an access-group filter, and the result count equals k under a selective filter.
- Given `FakeEmbedder`, when the same text is embedded twice, then the vectors are equal and unit length.

## Tasks (one task = one session)
Mode: **AI** = AI writes tests + code and explains · **You-test** = you write tests, AI writes code · **You** = you write both, AI hints and reviews.

### 0.1 Repo skeleton + tooling — AI
Tests (TDD order):
1. `test_settings_load_from_env_when_env_vars_set`
2. `test_settings_fail_when_required_var_missing`
Build: `backend/pyproject.toml` (uv), Phase-0 package dirs (see Decisions), `core/config.py` (pydantic-settings), `core/logging.py` (structlog JSON), ruff + mypy config, `.pre-commit-config.yaml` (ruff, gitleaks), `Makefile`, `.env.example`.

### 0.2 Compose stack + health — AI
Tests:
1. `test_healthz_returns_200`
2. `test_readyz_returns_503_when_db_down` (fake DB dependency)
3. `test_worker_stops_cleanly_when_cancelled`
Build: `workers/` heartbeat loop, `infra/docker-compose.yml` (ParadeDB pinned tag, api, worker), `infra/postgres/init.sql` (extensions), FastAPI app factory, `/healthz`, `/readyz`, `core/telemetry.py` (OTel console exporter).

### 0.3 Spike: pg_search + pgvector in one query — AI (you read the result)
Time box: half a day. Script in `infra/spikes/` (not production code).
Check: BM25 score + cosine distance + `access_groups &&` filter in one query; `hnsw.iterative_scan` fills k; pg_search tokenizer keeps `INV/24-25/0412` and a GSTIN intact.
Output: ADR-0004 "BM25 engine" (pg_search or bm25s fallback) + pinned image tag.

### 0.4 Test doubles — AI (show the test list to the user before code)
Tests:
1. `test_fake_embedder_is_deterministic_and_unit_length`
2. `test_fake_llm_returns_scripted_replies_in_order`
3. `test_fake_reranker_scores_by_token_overlap`
Build: Protocols in `llm/base.py`, `indexing/embedder.py`, `retrieval/rerank.py`; fakes next to them.

### 0.5 CI — AI
Build: `.github/workflows/ci.yml`: uv sync, `make lint`, `make test`, `make audit` (pip-audit), gitleaks (full history). No integration job yet: added in Phase 3 with the first integration test.
Check: no unit-test seam exists for a workflow file. The check is a real Actions run on the branch.
Known problems (2026-12-03): gitleaks job needed `pull-requests: read` (fixed in the job). GitHub starts runs late (many minutes). No branch protection on the free private repo. Details: `progress-tracker.md` Blockers.

## Interfaces
`Embedder.embed(texts) -> list[Vector]`, `Reranker.score(query, texts) -> list[float]`, `LLMClient.complete(messages, schema?) -> LLMResult(text|json, usage)`.

## Security notes
- `.env` never committed; `.env.example` only. gitleaks in pre-commit and CI.
- DB credentials only from env.

## Eval impact
None yet.

## Done
- [x] all acceptance criteria pass (stack checked by hand with docker compose; spike by script)
- [x] CI green on the branch
- [x] ADR-0004 written
- [x] CLAUDE.md commands section confirmed against the real Makefile
- [x] progress-tracker updated
