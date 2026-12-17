from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast

import httpx
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import verify_token


class _FakeSession:
    async def execute(self, statement: object) -> None:
        return None


class _FakeSessions:
    """Stands in for the session factory: the login only needs `begin()` and `execute()`."""

    @asynccontextmanager
    async def begin(self) -> AsyncIterator[_FakeSession]:
        yield _FakeSession()


def _client(settings: Settings) -> httpx.AsyncClient:
    sessions = cast("async_sessionmaker[AsyncSession]", _FakeSessions())
    app = create_app(settings=settings, sessions=sessions)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def _settings(**extra: Any) -> Settings:
    return Settings(
        _env_file=None,
        database_url=SecretStr("postgresql+psycopg://x"),
        jwt_secret=SecretStr("test-only-secret-that-is-not-the-public-default-01"),
        **extra,
    )


# A caller who asks for another tenant and an admin group.
GREEDY_BODY = {"tenant_id": "victim", "user_id": "root", "email": "r@x.io", "groups": ["admin"]}


async def test_login_signs_the_fixed_demo_identity_when_demo_mode_is_on() -> None:
    settings = _settings(demo_mode=True)
    async with _client(settings) as client:
        response = await client.post("/v1/dev/token", json=GREEDY_BODY)

    identity = verify_token(settings.jwt_secret, response.json()["access_token"])
    assert (identity.tenant_id, identity.user_id, identity.groups) == (
        "demo",
        "demo-user",
        ["finance"],
    )


async def test_login_is_refused_with_429_when_a_caller_goes_over_the_limit() -> None:
    settings = _settings(demo_mode=True, demo_login_limit_per_minute=2)
    async with _client(settings) as client:
        codes = [
            (await client.post("/v1/dev/token", json=GREEDY_BODY)).status_code for _ in range(3)
        ]

    assert codes == [200, 200, 429]


async def test_login_counts_callers_by_the_forwarded_address_when_behind_a_tunnel() -> None:
    settings = _settings(demo_mode=True, demo_login_limit_per_minute=1)
    async with _client(settings) as client:
        first = await client.post(
            "/v1/dev/token", json=GREEDY_BODY, headers={"X-Forwarded-For": "9.9.9.1"}
        )
        other = await client.post(
            "/v1/dev/token", json=GREEDY_BODY, headers={"X-Forwarded-For": "9.9.9.2"}
        )

    assert (first.status_code, other.status_code) == (200, 200)
