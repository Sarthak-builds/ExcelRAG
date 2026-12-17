from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.deps import caller_address, get_login_limiter, get_sessions, get_settings
from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.core.config import Settings
from excelrag.core.security import Identity, issue_token
from excelrag.db.models import Tenant, User

# Development only (ADR-0006): the app includes this router only when ENV=dev.
router = APIRouter(prefix="/v1/dev")


class DevTokenRequest(BaseModel):
    tenant_id: str
    user_id: str
    email: str
    groups: list[str]


DEMO_IDENTITY = DevTokenRequest(
    tenant_id="demo", user_id="demo-user", email="demo@demo.local", groups=["finance"]
)


class DevTokenResponse(BaseModel):
    access_token: str


@router.post("/token", response_model=DevTokenResponse)
async def dev_token(
    request: Request,
    body: DevTokenRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    sessions: Annotated[async_sessionmaker[AsyncSession], Depends(get_sessions)],
    limiter: Annotated[SlidingWindowLimiter | None, Depends(get_login_limiter)],
) -> DevTokenResponse:
    """Create the tenant and user if needed and sign a token for them."""
    if limiter is not None:
        limiter.check(caller_address(request))
    if settings.demo_mode:
        # The caller must not choose who they are on a public API.
        body = DEMO_IDENTITY
    async with sessions.begin() as session:
        await session.execute(
            insert(Tenant).values(id=body.tenant_id, name=body.tenant_id).on_conflict_do_nothing()
        )
        await session.execute(
            insert(User)
            .values(id=body.user_id, tenant_id=body.tenant_id, email=body.email, groups=body.groups)
            .on_conflict_do_update(index_elements=[User.id], set_={"groups": body.groups})
        )
    identity = Identity(user_id=body.user_id, tenant_id=body.tenant_id, groups=body.groups)
    return DevTokenResponse(access_token=issue_token(settings.jwt_secret, identity))
