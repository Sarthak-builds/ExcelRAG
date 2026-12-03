# One image for the API and the worker; docker-compose sets the start command.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /usr/local/bin/uv

# Run as a normal user, not root.
RUN useradd --create-home app
WORKDIR /app
RUN chown app:app /app
# Named volumes copy the owner of these folders, so the app user can write to them.
RUN mkdir -p /data/uploads /models && chown app:app /data/uploads /models
USER app

ENV UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"

# Dependencies first: this layer is cached until the lock file changes.
COPY --chown=app:app pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project

COPY --chown=app:app src ./src
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app migrations ./migrations
RUN uv sync --locked --no-dev

CMD ["uvicorn", "--factory", "excelrag.api.main:build_app", "--host", "0.0.0.0", "--port", "8000"]
