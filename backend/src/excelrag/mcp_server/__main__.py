"""Run the MCP server over stdio: `uv run --directory backend python -m excelrag.mcp_server`.

The caller is one user, named by a JWT in the EXCELRAG_MCP_TOKEN environment variable (the same
token the API takes; in dev, get one from /v1/dev/token). No token, no server."""

import os
import sys

from excelrag.core.config import Settings
from excelrag.core.security import verify_token
from excelrag.core.tracing import Tracing
from excelrag.db.session import create_engine, create_session_factory
from excelrag.mcp_server.server import build_server
from excelrag.mcp_server.tools import ExcelRagTools
from excelrag.retrieval.filters import SearchFilter
from excelrag.services.query_wiring import (
    build_retriever,
    build_sql_llm,
    sql_limits,
    tables_lookup,
)


def main() -> None:
    token = os.environ.get("EXCELRAG_MCP_TOKEN")
    if not token:
        sys.exit("Set EXCELRAG_MCP_TOKEN to a JWT (see /v1/dev/token in dev).")
    settings = Settings()
    identity = verify_token(settings.jwt_secret, token)
    sessions = create_session_factory(create_engine(settings.database_url))
    sql_llm = build_sql_llm(settings)
    if sql_llm is None:
        sys.exit("Set ANTHROPIC_API_KEY: run_sql needs a model.")
    tools = ExcelRagTools(
        SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups),
        build_retriever(settings, sessions, Tracing()),
        sql_llm,
        tables_lookup(sessions),
        sql_limits(settings),
        Tracing(),
    )
    build_server(tools).run("stdio")


if __name__ == "__main__":
    main()
