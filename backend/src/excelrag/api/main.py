from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.middleware import RequestContextMiddleware
from excelrag.api.routers import dev_auth, health, query, workbooks
from excelrag.core.config import Settings
from excelrag.core.errors import (
    FileRejectedError,
    ForbiddenGroupsError,
    GuardrailError,
    InvalidTokenError,
    LLMError,
    ModelLimitError,
    ReviewDeniedError,
    UnsupportedFileError,
    WorkbookNotFoundError,
)
from excelrag.core.logging import configure_logging
from excelrag.core.telemetry import build_tracing, instrument_app
from excelrag.db.health import DatabaseCheck, PostgresDatabaseCheck
from excelrag.db.session import create_engine, create_session_factory
from excelrag.services.ingest_service import IngestService
from excelrag.services.query_service import QueryService
from excelrag.services.query_wiring import build_query_service


def _error(status_code: int, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


def _register_error_handlers(app: FastAPI) -> None:
    async def unauthorized(_: Request, error: Exception) -> JSONResponse:
        return _error(401, error)

    async def forbidden(_: Request, error: Exception) -> JSONResponse:
        return _error(403, error)

    async def not_found(_: Request, error: Exception) -> JSONResponse:
        return _error(404, error)

    async def rejected(_: Request, error: Exception) -> JSONResponse:
        # 415 when the type is wrong; 413 for the size, zip-bomb and count limits.
        return _error(415 if isinstance(error, UnsupportedFileError) else 413, error)

    async def bad_gateway(_: Request, error: Exception) -> JSONResponse:
        return _error(502, error)  # the model service failed, not this app

    async def too_many(_: Request, error: Exception) -> JSONResponse:
        return _error(429, error)  # a model budget is used up

    async def refused(_: Request, error: Exception) -> JSONResponse:
        return _error(422, error)  # a guardrail or a human review stopped the call

    app.add_exception_handler(ModelLimitError, too_many)  # before its parent, LLMError
    app.add_exception_handler(GuardrailError, refused)
    app.add_exception_handler(ReviewDeniedError, refused)
    app.add_exception_handler(LLMError, bad_gateway)
    app.add_exception_handler(InvalidTokenError, unauthorized)
    app.add_exception_handler(ForbiddenGroupsError, forbidden)
    app.add_exception_handler(WorkbookNotFoundError, not_found)
    app.add_exception_handler(FileRejectedError, rejected)


def create_app(
    database_check: DatabaseCheck | None = None,
    *,
    settings: Settings | None = None,
    sessions: async_sessionmaker[AsyncSession] | None = None,
    ingest_service: IngestService | None = None,
    query_service: QueryService | None = None,
) -> FastAPI:
    """App factory: tests build their own app with fakes instead of a shared global."""
    app = FastAPI(title="ExcelRAG")
    app.add_middleware(RequestContextMiddleware)
    app.state.database_check = database_check
    app.state.settings = settings
    app.state.sessions = sessions
    app.state.ingest_service = ingest_service
    app.state.query_service = query_service
    app.include_router(health.router)
    app.include_router(workbooks.router)
    app.include_router(query.router)
    if settings is not None and settings.env == "dev":
        app.include_router(dev_auth.router)
    _register_error_handlers(app)
    return app


def build_app() -> FastAPI:
    """Production wiring. Run with `uvicorn --factory excelrag.api.main:build_app`."""
    settings = Settings()
    configure_logging(settings.log_level)
    engine = create_engine(settings.database_url)
    sessions = create_session_factory(engine)
    tracing, provider = build_tracing(settings, "excelrag-api")
    app = create_app(
        PostgresDatabaseCheck(engine),
        settings=settings,
        sessions=sessions,
        ingest_service=IngestService(sessions, settings.upload_dir),
        query_service=build_query_service(settings, sessions, tracing),
    )
    instrument_app(app, provider)
    return app
