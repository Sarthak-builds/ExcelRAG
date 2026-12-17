from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.deps import (
    caller_address,
    get_guest_cap,
    get_login_limiter,
    get_sessions,
    get_settings,
)
from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.core.config import Settings
from excelrag.core.errors import GuestsDisabledError
from excelrag.core.guest import new_guest_identity
from excelrag.core.security import issue_token
from excelrag.db.models import Tenant, User

router = APIRouter(prefix="/v1/dev")


class GuestTokenResponse(BaseModel):
    access_token: str
    expires_in_hours: int


@router.post("/guest", response_model=GuestTokenResponse)
async def guest_token(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    sessions: Annotated[async_sessionmaker[AsyncSession], Depends(get_sessions)],
    limiter: Annotated[SlidingWindowLimiter | None, Depends(get_login_limiter)],
    cap: Annotated[SlidingWindowLimiter | None, Depends(get_guest_cap)],
) -> GuestTokenResponse:
    """A private tenant for one visitor. The request body is never read."""
    if not settings.demo_mode or limiter is None or cap is None:
        raise GuestsDisabledError("guest sessions exist only in the public demo")
    limiter.check(caller_address(request))
    cap.check("all")  # one budget for everybody, so a flood cannot fill the disk
    identity = new_guest_identity()
    async with sessions.begin() as session:
        await session.execute(insert(Tenant).values(id=identity.tenant_id, name=identity.tenant_id))
        await session.execute(
            insert(User).values(
                id=identity.user_id,
                tenant_id=identity.tenant_id,
                email=f"{identity.user_id}@guest.local",
                groups=identity.groups,
            )
        )
    token = issue_token(settings.jwt_secret, identity, minutes=settings.guest_ttl_hours * 60)
    return GuestTokenResponse(access_token=token, expires_in_hours=settings.guest_ttl_hours)
