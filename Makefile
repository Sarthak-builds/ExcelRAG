# Targets are added by the task that needs them (see context/feature-specs/).
UV := uv run --directory backend

.PHONY: setup dev down worker test lint fmt audit synth eval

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
audit:
	$(UV) pip-audit --skip-editable

# Writes the synthetic workbooks (data/synth/out/, gitignored) and the eval set (data/eval/questions.v1.jsonl).
synth:
	$(UV) python -m excelrag.synth

# Runs the eval on the stub pipeline until Phase 4 adds real ones. Report: docs/eval-reports/.
eval:
	$(UV) python -m excelrag.eval
