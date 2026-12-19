from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.middleware import RequestContextMiddleware
from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.api.routers import dev_auth, guest_auth, health, memories, query, workbooks
from excelrag.core.config import Settings
from excelrag.core.errors import (
    FileRejectedError,
    ForbiddenGroupsError,
    GuardrailError,
    GuestLimitError,
    GuestsDisabledError,
    InvalidTokenError,
    LLMError,
    ModelLimitError,
    NameTakenError,
    PreferenceRejectedError,
    RateLimitedError,
    ReviewDeniedError,
    ThreadNotFoundError,
    UnsupportedFileError,
    UploadDisabledError,
    WorkbookNotFoundError,
)
from excelrag.core.logging import configure_logging
from excelrag.core.telemetry import build_tracing, instrument_app
from excelrag.db.health import DatabaseCheck, PostgresDatabaseCheck
from excelrag.db.session import create_engine, create_session_factory
from excelrag.features.ingest.service import IngestService
from excelrag.features.query.orchestration.preferences import PreferenceStore, postgres_preferences
from excelrag.features.query.orchestration.thread import postgres_thread_memory
from excelrag.features.query.services.conversation_service import ConversationService
from excelrag.features.query.services.query_service import QueryService
from excelrag.features.query.services.query_wiring import build_memory_llm, build_query_service

Lifespan = Callable[[FastAPI], AbstractAsyncContextManager[None]]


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

    async def conflict(_: Request, error: Exception) -> JSONResponse:
        return _error(409, error)  # the name is taken by a public sample

    async def refused(_: Request, error: Exception) -> JSONResponse:
        return _error(422, error)  # a guardrail or a human review stopped the call

    app.add_exception_handler(RateLimitedError, too_many)
    app.add_exception_handler(GuestLimitError, too_many)
    app.add_exception_handler(NameTakenError, conflict)
    app.add_exception_handler(ModelLimitError, too_many)  # before its parent, LLMError
    app.add_exception_handler(GuardrailError, refused)
    app.add_exception_handler(ReviewDeniedError, refused)
    app.add_exception_handler(PreferenceRejectedError, refused)
    app.add_exception_handler(LLMError, bad_gateway)
    app.add_exception_handler(InvalidTokenError, unauthorized)
    app.add_exception_handler(ForbiddenGroupsError, forbidden)
    app.add_exception_handler(UploadDisabledError, forbidden)
    app.add_exception_handler(GuestsDisabledError, forbidden)
    app.add_exception_handler(WorkbookNotFoundError, not_found)
    app.add_exception_handler(ThreadNotFoundError, not_found)
    app.add_exception_handler(FileRejectedError, rejected)


def create_app(
    database_check: DatabaseCheck | None = None,
    *,
    settings: Settings | None = None,
    sessions: async_sessionmaker[AsyncSession] | None = None,
    ingest_service: IngestService | None = None,
    query_service: QueryService | None = None,
    conversation_service: ConversationService | None = None,
    preferences: PreferenceStore | None = None,
    lifespan: Lifespan | None = None,
) -> FastAPI:
    """App factory: tests build their own app with fakes instead of a shared global."""
    app = FastAPI(title="ExcelRAG", lifespan=lifespan)
    app.add_middleware(RequestContextMiddleware)
    app.state.database_check = database_check
    app.state.settings = settings
    app.state.login_limiter = (
        SlidingWindowLimiter(settings.demo_login_limit_per_minute, window_seconds=60)
        if settings is not None and settings.demo_mode
        else None
    )
    app.state.guest_cap = (
        SlidingWindowLimiter(settings.guest_max_new_per_day, window_seconds=86400)
        if settings is not None and settings.demo_mode
        else None
    )
    app.state.upload_limiter = (
        SlidingWindowLimiter(settings.guest_uploads_per_hour, window_seconds=3600)
        if settings is not None and settings.demo_mode
        else None
    )
    app.state.question_limiter = (
        SlidingWindowLimiter(
            settings.guest_questions_per_hour,
            window_seconds=3600,
            message=f"question limit reached ({settings.guest_questions_per_hour}/hour): try later",
        )
        if settings is not None and settings.demo_mode
        else None
    )
    app.state.sessions = sessions
    app.state.ingest_service = ingest_service
    app.state.query_service = query_service
    app.state.conversation_service = conversation_service
    app.state.preferences = preferences
    app.include_router(health.router)
    app.include_router(workbooks.router)
    app.include_router(query.router)
    app.include_router(memories.router)
    if settings is not None and settings.env == "dev":
        app.include_router(dev_auth.router)
        app.include_router(guest_auth.router)
    _register_error_handlers(app)
    return app


def build_app() -> FastAPI:
    """Production wiring. Run with `uvicorn --factory excelrag.api.main:build_app`."""
    settings = Settings()
    configure_logging(settings.log_level)
    engine = create_engine(settings.database_url)
    sessions = create_session_factory(engine)
    tracing, provider = build_tracing(settings, "excelrag-api")
    query_service = build_query_service(settings, sessions, tracing)
    memory_llm = build_memory_llm(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # The thread store keeps one connection open for the life of the app.
        if query_service is None or memory_llm is None:
            yield
            return
        url = settings.database_url.get_secret_value()
        async with postgres_thread_memory(url) as memory, postgres_preferences(url) as likes:
            app.state.preferences = likes
            app.state.conversation_service = ConversationService(
                query_service, memory, likes, memory_llm
            )
            yield

    app = create_app(
        PostgresDatabaseCheck(engine),
        settings=settings,
        sessions=sessions,
        ingest_service=IngestService(
            sessions, settings.upload_dir, guest_max_files=settings.guest_max_files
        ),
        query_service=query_service,
        lifespan=lifespan,
    )
    instrument_app(app, provider)
    return app
