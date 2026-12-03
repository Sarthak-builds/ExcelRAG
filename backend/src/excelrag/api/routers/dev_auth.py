from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.deps import get_sessions, get_settings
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


class DevTokenResponse(BaseModel):
    access_token: str


@router.post("/token", response_model=DevTokenResponse)
async def dev_token(
    body: DevTokenRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    sessions: Annotated[async_sessionmaker[AsyncSession], Depends(get_sessions)],
) -> DevTokenResponse:
    """Create the tenant and user if needed and sign a token for them."""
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
