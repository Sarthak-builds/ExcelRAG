# Targets are added by the task that needs them (see context/feature-specs/).
UV := uv run --directory backend

.PHONY: purge-threads purge-guests api-client ui-test graph eval-gate eval-compare setup dev down worker test lint fmt audit synth eval test-int test-slow migrate migration demo-data ui

setup:
	uv sync --directory backend
	uv run --directory backend pre-commit install

# Needs Docker running and a root .env (copy .env.example).
dev:
	docker compose --env-file .env -f infra/docker-compose.yml up --build

down:
	docker compose --env-file .env -f infra/docker-compose.yml down

# Worker on the host (not in Docker).
worker:
	$(UV) python -m excelrag.workers

test:
	$(UV) pytest tests/unit -q

lint:
	$(UV) ruff format --check .
	$(UV) ruff check .
	$(UV) mypy src tests

fmt:
	$(UV) ruff format .
	$(UV) ruff check --fix .

# --skip-editable: our own package is not on PyPI, so it cannot be audited.
# orjson 3.13.0 (via langgraph) has 4 advisories with no fixed version yet (2026-12-11). Remove the ignores when orjson has a fix.
audit:
	$(UV) pip-audit --skip-editable --ignore-vuln PYSEC-2026-4403 --ignore-vuln PYSEC-2026-4404 --ignore-vuln PYSEC-2026-4405 --ignore-vuln PYSEC-2026-4406

# Writes the synthetic workbooks (data/synth/out/, gitignored) and the eval set (data/eval/questions.v1.jsonl).
synth:
	$(UV) python -m excelrag.features.evaluate.synth

# Eval report in docs/eval-reports/. No ABL: the stub pipeline. ABL=A0..A3 or ABL=all: real retrieval; ABL=A4: router + SQL + answers; ANSWERS=1: A3 + answers
# (replayed from data/eval/replies/; LIVE=1 calls the model, needs ANTHROPIC_API_KEY)
# (needs Postgres from `make dev`, migrations applied, `make synth` done, and the bge models).
eval:
	$(UV) python -m excelrag.features.evaluate.eval $(if $(ABL),--ablation $(ABL),) $(if $(ANSWERS),--answers,) $(if $(LIVE),--live,)

# Needs Docker running. Starts a real ParadeDB container (testcontainers).
test-int:
	$(UV) pytest tests/integration -q -m integration

# Real bge-m3 model: 2+ GB download. Set MODEL_CACHE_DIR to a drive with room.
test-slow:
	$(UV) pytest tests/slow -q -m slow

migrate:
	$(UV) alembic upgrade head

# Usage: make migration m="add column"
migration:
	$(UV) alembic revision -m "$(m)"

# Files the UI reads (frontend/public/demo/). Add RETRIEVAL=1 to record the search too (needs Postgres + bge-m3).
demo-data:
	$(UV) python -m excelrag.features.evaluate.demo $(if $(RETRIEVAL),--retrieval,)

# The demo UI at http://localhost:5173 (reads the recorded files; needs no API).
ui:
	npm --prefix frontend install
	npm --prefix frontend run dev

# Questions fixed and broken between two saved eval reports. Usage: make eval-compare A=2026-12-05-A1.json B=2026-12-05-A2.json
eval-compare:
	$(UV) python -m excelrag.features.evaluate.eval.compare $(A) $(B)

# The CI gate: fails if run B leaks, or loses more than 4 points of recall or answer match against baseline A.
# Usage: make eval-gate A=2026-12-03-stub.json B=<new report>.json
eval-gate:
	$(UV) python -m excelrag.features.evaluate.eval.gate $(A) $(B)

# Deletes conversations idle longer than THREAD_TTL_DAYS (ADR-0010). Run it daily.
purge-threads:
	$(UV) excelrag purge-threads

# Delete guests older than GUEST_TTL_HOURS: rows, files, memory (the worker does it hourly in demo mode).
purge-guests:
	$(UV) excelrag purge-guests

# Draws the query and answer graphs into docs/query-graph.md (Mermaid).
graph:
	$(UV) python -m excelrag.features.query.orchestration.diagram

# The API contract -> frontend/openapi.json -> frontend/src/api/schema.d.ts (types are never written by hand).
api-client:
	$(UV) python -m excelrag.api.openapi
	npm --prefix frontend run api:types

ui-test:
	npm --prefix frontend test
