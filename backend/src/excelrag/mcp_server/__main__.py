"""Run the MCP server: `uv run --directory backend python -m excelrag.mcp_server [--http]`.

stdio (default): one user for the whole session, named by a JWT in EXCELRAG_MCP_TOKEN. The token is
checked again on every tool call, so the session ends when it expires.
--http: streamable HTTP on --port. Every request carries its own `Authorization: Bearer <jwt>`;
the same JWT as the REST API (in dev, get one from /v1/dev/token)."""

import argparse
import os
import sys

from mcp.server.auth.settings import AuthSettings
from pydantic import AnyHttpUrl

from excelrag.core.config import Settings
from excelrag.core.tracing import Tracing
from excelrag.db.session import create_engine, create_session_factory
from excelrag.features.query.services.query_wiring import (
    build_retriever,
    build_sql_llm,
    sql_limits,
    tables_lookup,
)
from excelrag.mcp_server.auth import JwtTokenVerifier, UserProvider, request_user, stdio_user
from excelrag.mcp_server.server import build_server
from excelrag.mcp_server.tools import ExcelRagTools


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="excelrag.mcp_server")
    parser.add_argument("--http", action="store_true", help="streamable HTTP instead of stdio")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    settings = Settings()
    sql_llm = build_sql_llm(settings)
    if sql_llm is None:
        sys.exit("Set the API key of LLM_PROVIDER: run_sql needs a model.")
    user_for: UserProvider
    if args.http:
        user_for = request_user
    else:
        token = os.environ.get("EXCELRAG_MCP_TOKEN")
        if not token:
            sys.exit("Set EXCELRAG_MCP_TOKEN to a JWT (see /v1/dev/token in dev).")
        user_for = stdio_user(settings.jwt_secret, token)
        user_for()  # fail now, not at the first tool call, when the token is bad
    sessions = create_session_factory(create_engine(settings.database_url))
    tools = ExcelRagTools(
        user_for,
        build_retriever(settings, sessions, Tracing()),
        sql_llm,
        tables_lookup(sessions, settings.tables_dir),
        sql_limits(settings),
        Tracing(),
    )
    if not args.http:
        build_server(tools).run("stdio")
        return
    url = AnyHttpUrl(settings.mcp_public_url)
    auth = AuthSettings(issuer_url=url, resource_server_url=url)
    server = build_server(tools, JwtTokenVerifier(settings.jwt_secret), auth)
    server.run("streamable-http", port=args.port)


if __name__ == "__main__":
    main()
