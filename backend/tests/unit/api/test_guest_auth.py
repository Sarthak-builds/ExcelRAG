from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, cast

import httpx
import jwt
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import verify_token

SECRET = "test-only-secret-that-is-not-the-public-default-01"  # noqa: S105


class _FakeSession:
    async def execute(self, statement: object) -> None:
        return None


class _FakeSessions:
    @asynccontextmanager
    async def begin(self) -> AsyncIterator[_FakeSession]:
        yield _FakeSession()


def _client(**extra: Any) -> tuple[httpx.AsyncClient, Settings]:
    settings = Settings(
        _env_file=None,
        database_url=SecretStr("postgresql+psycopg://x"),
        jwt_secret=SecretStr(SECRET),
        **extra,
    )
    sessions = cast("async_sessionmaker[AsyncSession]", _FakeSessions())
    app = create_app(settings=settings, sessions=sessions)
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test"), settings


async def test_guest_login_signs_a_guest_tenant_with_the_sample_group_when_demo_mode_is_on() -> (
    None
):
    client, settings = _client(demo_mode=True)
    async with client:
        response = await client.post("/v1/dev/guest")

    identity = verify_token(settings.jwt_secret, response.json()["access_token"])
    assert identity.tenant_id.startswith("guest-")
    assert identity.user_id.startswith("guest-")
    assert identity.groups == ["finance"]


async def test_each_guest_login_gets_its_own_tenant() -> None:
    client, settings = _client(demo_mode=True)
    async with client:
        first = (await client.post("/v1/dev/guest")).json()["access_token"]
        second = (await client.post("/v1/dev/guest")).json()["access_token"]

    tenants = {verify_token(settings.jwt_secret, t).tenant_id for t in (first, second)}
    assert len(tenants) == 2


async def test_guest_login_ignores_the_body_when_the_caller_asks_for_a_tenant_and_groups() -> None:
    client, settings = _client(demo_mode=True)
    greedy = {"tenant_id": "demo", "user_id": "root", "groups": ["admin"]}
    async with client:
        response = await client.post("/v1/dev/guest", json=greedy)

    identity = verify_token(settings.jwt_secret, response.json()["access_token"])
    assert identity.tenant_id.startswith("guest-")
    assert identity.groups == ["finance"]


async def test_guest_token_lives_for_the_configured_hours() -> None:
    client, _ = _client(demo_mode=True, guest_ttl_hours=24)
    async with client:
        token = (await client.post("/v1/dev/guest")).json()["access_token"]

    claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    hours = (datetime.fromtimestamp(claims["exp"], UTC) - datetime.now(UTC)).total_seconds() / 3600
    assert 23.9 < hours <= 24.0


async def test_guest_login_is_refused_with_403_when_demo_mode_is_off() -> None:
    client, _ = _client(demo_mode=False)
    async with client:
        response = await client.post("/v1/dev/guest")

    assert response.status_code == 403


async def test_guest_login_is_refused_with_429_when_the_daily_cap_is_reached() -> None:
    client, _ = _client(demo_mode=True, guest_max_new_per_day=2, demo_login_limit_per_minute=50)
    async with client:
        codes = [(await client.post("/v1/dev/guest")).status_code for _ in range(3)]

    assert codes == [200, 200, 429]
