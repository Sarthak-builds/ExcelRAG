# Targets are added by the task that needs them (see context/feature-specs/).
UV := uv run --directory backend

.PHONY: setup test lint fmt audit

setup:
	uv sync --directory backend
	uv run --directory backend pre-commit install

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
