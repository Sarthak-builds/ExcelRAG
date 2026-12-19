import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.guest import new_guest_identity
from excelrag.core.security import Identity
from excelrag.db.models import Tenant, User
from excelrag.features.ingest.indexing.guest_purge import purge_guests
from excelrag.features.ingest.service import IngestService
from tests.fixtures.workbooks import plain

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]
TTL = timedelta(hours=24)


async def _make_guest(sessions: Sessions, age: timedelta) -> Identity:
    guest = new_guest_identity()
    async with sessions.begin() as session:
        session.add(Tenant(id=guest.tenant_id, name=guest.tenant_id))
        await session.flush()
        session.add(
            User(id=guest.user_id, tenant_id=guest.tenant_id, email=f"{guest.user_id}@g.local",
                 groups=guest.groups)
        )  # fmt: skip
        await session.execute(
            text("UPDATE tenants SET created_at = :at WHERE id = :id"),
            {"at": datetime.now(UTC) - age, "id": guest.tenant_id},
        )
    return guest


async def _count(sessions: Sessions, table: str, tenant: str) -> int:
    async with sessions() as session:
        return (
            await session.scalar(
                text(f"SELECT count(*) FROM {table} WHERE tenant_id = :t"),
                {"t": tenant},
            )
            or 0
        )


async def _upload(
    sessions: Sessions, tmp_path: Path, guest: Identity, name: str, rows: int
) -> tuple[uuid.UUID, Path, Path]:
    uploads, tables = tmp_path / "uploads", tmp_path / "tables"
    content = plain(tmp_path / f"src-{name}", rows=rows).read_bytes()
    submission = await IngestService(sessions, uploads).submit_guest(guest, name, content)
    stored = uploads / f"{hashlib.sha256(content).hexdigest()}.xlsx"
    snapshot = tables / str(submission.workbook_id)
    snapshot.mkdir(parents=True)
    (snapshot / "t.parquet").write_bytes(b"x")
    return submission.workbook_id, stored, snapshot


async def _purge(sessions: Sessions, tmp_path: Path) -> list[str]:
    return await purge_guests(sessions, tmp_path / "uploads", tmp_path / "tables", TTL)


async def test_purge_deletes_rows_and_files_when_a_guest_is_older_than_the_ttl(
    sessions: Sessions, tmp_path: Path
) -> None:
    guest = await _make_guest(sessions, timedelta(hours=25))
    _, stored, snapshot = await _upload(sessions, tmp_path, guest, "a.xlsx", 3)

    deleted = await _purge(sessions, tmp_path)

    assert guest.tenant_id in deleted
    assert await _count(sessions, "workbooks", guest.tenant_id) == 0
    assert await _count(sessions, "users", guest.tenant_id) == 0
    async with sessions() as session:
        gone = await session.scalar(
            text("SELECT count(*) FROM tenants WHERE id = :i"), {"i": guest.tenant_id}
        )
    assert gone == 0
    assert not stored.exists()
    assert not snapshot.exists()


async def test_purge_keeps_a_guest_that_is_younger_than_the_ttl(
    sessions: Sessions, tmp_path: Path
) -> None:
    guest = await _make_guest(sessions, timedelta(hours=1))
    _, stored, snapshot = await _upload(sessions, tmp_path, guest, "a.xlsx", 3)

    await _purge(sessions, tmp_path)

    assert await _count(sessions, "workbooks", guest.tenant_id) == 1
    assert stored.exists()
    assert snapshot.exists()


async def test_purge_keeps_an_old_tenant_that_is_not_a_guest(
    sessions: Sessions, tmp_path: Path, tenant: str
) -> None:
    async with sessions.begin() as session:
        await session.execute(
            text("UPDATE tenants SET created_at = :at WHERE id = :id"),
            {"at": datetime.now(UTC) - timedelta(days=90), "id": tenant},
        )

    await _purge(sessions, tmp_path)

    async with sessions() as session:
        kept = await session.scalar(
            text("SELECT count(*) FROM tenants WHERE id = :i"), {"i": tenant}
        )
    assert kept == 1


async def test_purge_keeps_an_upload_file_that_another_tenant_still_uses(
    sessions: Sessions, tmp_path: Path
) -> None:
    old = await _make_guest(sessions, timedelta(hours=25))
    live = await _make_guest(sessions, timedelta(hours=1))
    _, shared, _ = await _upload(sessions, tmp_path, old, "a.xlsx", 3)
    uploads = tmp_path / "uploads"
    content = shared.read_bytes()  # the same bytes: the same file name on disk
    await IngestService(sessions, uploads).submit_guest(live, "a.xlsx", content)

    await _purge(sessions, tmp_path)

    assert shared.exists()
    assert await _count(sessions, "workbooks", live.tenant_id) == 1
