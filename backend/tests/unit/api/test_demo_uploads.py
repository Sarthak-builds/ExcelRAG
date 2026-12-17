from typing import Any

import httpx
from pydantic import SecretStr

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import Identity, issue_token

DEMO_USER = Identity(user_id="demo-user", tenant_id="demo", groups=["finance"])


def _settings(**extra: Any) -> Settings:
    return Settings(
        _env_file=None,
        database_url=SecretStr("postgresql+psycopg://x"),
        jwt_secret=SecretStr("test-only-secret-that-is-not-the-public-default-01"),
        **extra,
    )


async def _upload(settings: Settings) -> httpx.Response:
    app = create_app(settings=settings)
    token = issue_token(settings.jwt_secret, DEMO_USER)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post(
            "/v1/workbooks",
            files={"file": ("sales.xlsx", b"PK-not-read")},
            headers={"Authorization": f"Bearer {token}"},
        )


async def test_upload_is_refused_with_403_when_demo_mode_is_on() -> None:
    response = await _upload(_settings(demo_mode=True))

    assert response.status_code == 403
    assert "demo" in response.json()["detail"]
