import httpx

from excelrag.api.deps import get_database_check
from excelrag.api.main import create_app
from excelrag.db.health import FakeDatabaseCheck


async def test_healthz_returns_200() -> None:
    app = create_app()
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_readyz_returns_503_when_db_down() -> None:
    app = create_app()
    app.dependency_overrides[get_database_check] = lambda: FakeDatabaseCheck(is_up=False)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readyz")

    assert response.status_code == 503


async def test_readyz_returns_200_when_db_up() -> None:
    app = create_app()
    app.dependency_overrides[get_database_check] = lambda: FakeDatabaseCheck(is_up=True)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readyz")

    assert response.status_code == 200


async def test_response_carries_the_request_id_from_the_caller() -> None:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz", headers={"X-Request-ID": "abc123"})
    assert response.headers["X-Request-ID"] == "abc123"


async def test_response_gets_a_request_id_when_the_caller_sends_none() -> None:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")
    assert len(response.headers["X-Request-ID"]) == 32
