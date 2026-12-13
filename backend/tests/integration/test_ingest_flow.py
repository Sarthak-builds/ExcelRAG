import asyncio
import tempfile
import uuid
from collections.abc import AsyncIterator, Sequence
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.db.models import Chunk, IngestJob
from excelrag.embedding.embedder import FakeEmbedder, Vector
from excelrag.features.ingest import queue
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.ingest.ingestion.limits import IngestionLimits
from excelrag.features.ingest.service import IngestService
from excelrag.workers.ingest_worker import process_next
from tests.fixtures.workbooks import plain

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture(autouse=True)
async def _empty_queue(sessions: Sessions) -> None:
    """Other tests leave jobs behind; this test must only see its own."""
    async with sessions.begin() as session:
        await session.execute(text("UPDATE ingest_jobs SET state = 'done'"))


@pytest.fixture
async def client(
    sessions: Sessions, tmp_path: Path, migrated_url: str
) -> AsyncIterator[httpx.AsyncClient]:
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(migrated_url),
        env="dev",
        upload_dir=tmp_path / "uploads",
    )
    service = IngestService(sessions, settings.upload_dir, IngestionLimits(max_file_bytes=20_000))
    app = create_app(settings=settings, sessions=sessions, ingest_service=service)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as http:
        yield http


async def _token(
    client: httpx.AsyncClient, tenant: str, groups: Sequence[str] = ("finance",)
) -> dict[str, str]:
    body = {
        "tenant_id": tenant,
        "user_id": f"u-{tenant}",
        "email": f"{tenant}@x.in",
        "groups": list(groups),
    }
    response = await client.post("/v1/dev/token", json=body)
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def _upload(
    client: httpx.AsyncClient, headers: dict[str, str], path: Path, name: str = "Sales.xlsx"
) -> httpx.Response:
    files = {"file": (name, await asyncio.to_thread(path.read_bytes), XLSX)}
    return await client.post("/v1/workbooks", files=files, headers=headers)


async def _work(sessions: Sessions, embedder: FakeEmbedder | None = None) -> bool:
    return await process_next(
        sessions,
        embedder or FakeEmbedder(1024),
        WhitespaceCounter(),
        budget=400,
        overlap=1,
        tables_dir=Path(tempfile.gettempdir()) / "excelrag-test-tables",
    )


async def test_upload_returns_202_and_worker_makes_chunks_searchable(
    client: httpx.AsyncClient, sessions: Sessions, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    response = await _upload(client, headers, plain(tmp_path / "a.xlsx", rows=5))
    assert response.status_code == 202
    workbook_id = response.json()["workbook_id"]
    assert (await client.get(f"/v1/workbooks/{workbook_id}", headers=headers)).json()[
        "status"
    ] == "queued"

    assert await _work(sessions) is True

    body = (await client.get(f"/v1/workbooks/{workbook_id}", headers=headers)).json()
    assert (body["status"], body["is_current"], body["version"]) == ("ready", True, 1)
    async with sessions() as session:
        count = await session.scalar(
            select(func.count())
            .select_from(Chunk)
            .where(Chunk.workbook_id == uuid.UUID(workbook_id), Chunk.is_current)
        )
    assert count
    assert count >= 1
    assert await _work(sessions) is False


async def test_same_file_uploaded_twice_returns_200_and_same_workbook(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    path = plain(tmp_path / "a.xlsx")
    first = await _upload(client, headers, path)
    second = await _upload(client, headers, path)
    assert (first.status_code, second.status_code) == (202, 200)
    assert first.json()["workbook_id"] == second.json()["workbook_id"]


async def test_changed_file_becomes_new_version_and_retires_old_one(
    client: httpx.AsyncClient, sessions: Sessions, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    first = await _upload(client, headers, plain(tmp_path / "a.xlsx", rows=60))
    await _work(sessions)
    second = await _upload(client, headers, plain(tmp_path / "b.xlsx", rows=61))
    await _work(sessions)
    old = (await client.get(f"/v1/workbooks/{first.json()['workbook_id']}", headers=headers)).json()
    new = (
        await client.get(f"/v1/workbooks/{second.json()['workbook_id']}", headers=headers)
    ).json()
    assert (old["is_current"], new["is_current"], new["version"]) == (False, True, 2)


async def test_upload_returns_413_when_file_is_too_large(client: httpx.AsyncClient) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    files = {"file": ("big.xlsx", b"PK\x03\x04" + b"0" * 30_000, XLSX)}
    assert (await client.post("/v1/workbooks", files=files, headers=headers)).status_code == 413


async def test_upload_returns_415_when_type_is_not_allowed(client: httpx.AsyncClient) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    files = {"file": ("notes.txt", b"hello", "text/plain")}
    assert (await client.post("/v1/workbooks", files=files, headers=headers)).status_code == 415


async def test_upload_returns_401_when_token_is_missing(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    assert (await _upload(client, {}, plain(tmp_path / "a.xlsx"))).status_code == 401


async def test_upload_returns_403_when_groups_are_not_the_users(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    files = {"file": ("Sales.xlsx", plain(tmp_path / "a.xlsx").read_bytes(), XLSX)}
    response = await client.post(
        "/v1/workbooks", files=files, data={"access_groups": "admin"}, headers=headers
    )
    assert response.status_code == 403


async def test_status_returns_404_when_workbook_belongs_to_another_tenant(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    owner = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    other = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    workbook_id = (await _upload(client, owner, plain(tmp_path / "a.xlsx"))).json()["workbook_id"]
    assert (await client.get(f"/v1/workbooks/{workbook_id}", headers=other)).status_code == 404


async def test_status_returns_404_when_caller_is_not_in_a_group_of_the_file(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    tenant = f"t{uuid.uuid4().hex[:6]}"
    hr = await _token(client, tenant, groups=("hr",))
    finance = await _token(client, tenant, groups=("finance",))
    workbook_id = (await _upload(client, hr, plain(tmp_path / "a.xlsx"))).json()["workbook_id"]

    assert (await client.get(f"/v1/workbooks/{workbook_id}", headers=finance)).status_code == 404
    assert (await client.get(f"/v1/workbooks/{workbook_id}", headers=hr)).status_code == 200


async def test_two_workers_claim_different_jobs(
    client: httpx.AsyncClient, sessions: Sessions, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    await _upload(client, headers, plain(tmp_path / "a.xlsx", rows=2), "A.xlsx")
    await _upload(client, headers, plain(tmp_path / "b.xlsx", rows=3), "B.xlsx")
    async with sessions.begin() as one, sessions.begin() as two:
        first = await queue.claim(one)
        second = await queue.claim(two)  # does not wait for `one`: SKIP LOCKED
        third = await queue.claim(two)
    assert first is not None
    assert second is not None
    assert first.id != second.id
    assert third is None


class _BrokenEmbedder(FakeEmbedder):
    def embed(self, texts: Sequence[str]) -> list[Vector]:
        raise RuntimeError("model is down")


async def test_failed_job_is_retried_then_marked_failed(
    client: httpx.AsyncClient, sessions: Sessions, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    workbook_id = (await _upload(client, headers, plain(tmp_path / "a.xlsx"))).json()["workbook_id"]
    broken = _BrokenEmbedder(1024)
    for _ in range(queue.MAX_ATTEMPTS):
        assert await _work(sessions, broken) is True
    assert await _work(sessions, broken) is False  # out of attempts: the job is not taken again
    async with sessions() as session:
        job = await session.scalar(
            select(IngestJob).where(IngestJob.workbook_id == uuid.UUID(workbook_id))
        )
    assert job is not None
    assert (job.state, job.attempts, job.error) == ("failed", queue.MAX_ATTEMPTS, "model is down")
    body = (await client.get(f"/v1/workbooks/{workbook_id}", headers=headers)).json()
    assert body["status"] == "failed"


async def test_list_returns_the_callers_files_when_they_are_in_the_callers_groups(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    headers = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    await _upload(client, headers, plain(tmp_path / "a.xlsx"), name="Sales.xlsx")

    listed = (await client.get("/v1/workbooks", headers=headers)).json()

    assert [(w["name"], w["status"], w["version"]) for w in listed] == [("Sales.xlsx", "queued", 1)]


async def test_list_hides_files_of_another_tenant(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    owner = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    other = await _token(client, f"t{uuid.uuid4().hex[:6]}")
    await _upload(client, owner, plain(tmp_path / "a.xlsx"))

    assert (await client.get("/v1/workbooks", headers=other)).json() == []


async def test_list_hides_files_when_the_caller_is_not_in_a_group_of_the_file(
    client: httpx.AsyncClient, tmp_path: Path
) -> None:
    tenant = f"t{uuid.uuid4().hex[:6]}"
    hr = await _token(client, tenant, groups=("hr",))
    finance = await _token(client, tenant, groups=("finance",))
    await _upload(client, hr, plain(tmp_path / "salaries.xlsx"), name="Salaries.xlsx")

    assert (await client.get("/v1/workbooks", headers=finance)).json() == []
    assert len((await client.get("/v1/workbooks", headers=hr)).json()) == 1
