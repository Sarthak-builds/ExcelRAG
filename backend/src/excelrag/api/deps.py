from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.core.config import Settings
from excelrag.core.errors import InvalidTokenError
from excelrag.core.security import Identity, verify_token
from excelrag.db.health import DatabaseCheck
from excelrag.features.ingest.service import IngestService
from excelrag.features.query.orchestration.preferences import PreferenceStore
from excelrag.features.query.services.conversation_service import ConversationService
from excelrag.features.query.services.query_service import QueryService

_bearer = HTTPBearer(auto_error=False)


def get_database_check(request: Request) -> DatabaseCheck:
    """The app owns its checks (set in `create_app`); tests override this with a fake."""
    check: DatabaseCheck = request.app.state.database_check
    return check


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_login_limiter(request: Request) -> SlidingWindowLimiter | None:
    limiter: SlidingWindowLimiter | None = request.app.state.login_limiter
    return limiter


def get_guest_cap(request: Request) -> SlidingWindowLimiter | None:
    cap: SlidingWindowLimiter | None = request.app.state.guest_cap
    return cap


def get_upload_limiter(request: Request) -> SlidingWindowLimiter | None:
    limiter: SlidingWindowLimiter | None = request.app.state.upload_limiter
    return limiter


def get_question_limiter(request: Request) -> SlidingWindowLimiter | None:
    limiter: SlidingWindowLimiter | None = request.app.state.question_limiter
    return limiter


def caller_address(request: Request) -> str:
    """The last X-Forwarded-For entry comes from our own tunnel; earlier ones can be forged."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def get_sessions(request: Request) -> async_sessionmaker[AsyncSession]:
    sessions: async_sessionmaker[AsyncSession] = request.app.state.sessions
    return sessions


def get_ingest_service(request: Request) -> IngestService:
    service: IngestService = request.app.state.ingest_service
    return service


def get_query_service(request: Request) -> QueryService:
    service: QueryService | None = request.app.state.query_service
    if service is None:  # no model is configured (no API key for LLM_PROVIDER)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "no answer model is configured")
    return service


def get_conversation_service(request: Request) -> ConversationService | None:
    """None when no thread store is set up: /v1/query then answers without memory."""
    service: ConversationService | None = request.app.state.conversation_service
    return service


def get_preferences(request: Request) -> PreferenceStore | None:
    store: PreferenceStore | None = request.app.state.preferences
    return store


def get_identity(
    settings: Annotated[Settings, Depends(get_settings)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Identity:
    """Who is calling, from the verified token only (never from the request body)."""
    if credentials is None:
        raise InvalidTokenError("missing bearer token")
    return verify_token(settings.jwt_secret, credentials.credentials)
