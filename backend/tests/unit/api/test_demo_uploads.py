import uuid
from typing import Any, cast

import httpx
from pydantic import SecretStr

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import Identity, issue_token
from excelrag.features.ingest.service import IngestService, Submission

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


class _FakeIngest:
    """Stands in for IngestService: the route only needs the size limit and `submit_guest`."""

    max_bytes = 50 * 1024 * 1024

    def __init__(self) -> None:
        self.guests: list[str] = []

    async def submit_guest(self, identity: Identity, filename: str, content: bytes) -> Submission:
        self.guests.append(identity.tenant_id)
        return Submission(uuid.uuid4(), "queued", created=True)


GUEST = Identity(user_id="guest-1", tenant_id="guest-1", groups=["finance"])


async def _guest_upload(
    settings: Settings, content: bytes = b"PK-small", times: int = 1, **form: Any
) -> tuple[list[httpx.Response], _FakeIngest]:
    fake = _FakeIngest()
    app = create_app(settings=settings, ingest_service=cast("IngestService", fake))
    token = issue_token(settings.jwt_secret, GUEST)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        responses = [
            await client.post(
                "/v1/workbooks",
                files={"file": ("mine.xlsx", content)},
                data=form,
                headers={"Authorization": f"Bearer {token}"},
            )
            for _ in range(times)
        ]
    return responses, fake


async def test_guest_upload_is_accepted_when_demo_mode_is_on() -> None:
    responses, fake = await _guest_upload(_settings(demo_mode=True))

    assert responses[0].status_code == 202
    assert fake.guests == ["guest-1"]


async def test_guest_upload_ignores_the_access_groups_field_when_the_caller_sends_one() -> None:
    responses, _ = await _guest_upload(_settings(demo_mode=True), access_groups="admin")

    assert responses[0].status_code == 202  # not 403: the field is never read for a guest


async def test_guest_upload_is_refused_with_413_when_the_file_is_over_the_guest_limit() -> None:
    settings = _settings(demo_mode=True, guest_max_file_mb=1)
    responses, fake = await _guest_upload(settings, content=b"x" * (1024 * 1024 + 1))

    assert responses[0].status_code == 413
    assert fake.guests == []


async def test_guest_upload_is_refused_with_429_when_a_caller_goes_over_the_upload_limit() -> None:
    settings = _settings(demo_mode=True, guest_uploads_per_hour=2)
    responses, _ = await _guest_upload(settings, times=3)

    assert [r.status_code for r in responses] == [202, 202, 429]
