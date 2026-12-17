import uuid
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.errors import GuestLimitError, NameTakenError
from excelrag.core.guest import GUEST_GROUPS, new_guest_identity
from excelrag.core.security import Identity
from excelrag.db.models import Tenant, User, Workbook
from excelrag.features.ingest.indexing.public_samples import mark_tenant_public
from excelrag.features.ingest.service import IngestService
from tests.fixtures.workbooks import plain
from tests.integration.seed import group, one_hot, seed

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


async def mark_tenant_private(session: AsyncSession, tenant: str) -> None:
    for table in ("workbooks", "chunks", "workbook_tables"):
        await session.execute(
            text(f"UPDATE {table} SET is_public = false WHERE tenant_id = :t"),
            {"t": tenant},
        )


async def _guest(sessions: Sessions) -> Identity:
    identity = new_guest_identity()
    async with sessions.begin() as session:
        session.add(Tenant(id=identity.tenant_id, name=identity.tenant_id))
        await session.flush()
        session.add(
            User(
                id=identity.user_id,
                tenant_id=identity.tenant_id,
                email=f"{identity.user_id}@guest.local",
                groups=identity.groups,
            )
        )
    return identity


def _service(sessions: Sessions, tmp_path: Path, max_files: int = 2) -> IngestService:
    return IngestService(sessions, tmp_path / "uploads", guest_max_files=max_files)


def _book(tmp_path: Path, name: str, rows: int) -> bytes:
    return plain(tmp_path / name, rows=rows).read_bytes()


async def test_guest_upload_is_refused_when_the_guest_has_the_maximum_number_of_files(
    sessions: Sessions, tmp_path: Path
) -> None:
    service, guest = _service(sessions, tmp_path), await _guest(sessions)
    await service.submit_guest(guest, "a.xlsx", _book(tmp_path, "a.xlsx", 3))
    await service.submit_guest(guest, "b.xlsx", _book(tmp_path, "b.xlsx", 4))

    with pytest.raises(GuestLimitError):
        await service.submit_guest(guest, "c.xlsx", _book(tmp_path, "c.xlsx", 5))


async def test_guest_may_upload_a_new_version_of_a_file_when_at_the_file_limit(
    sessions: Sessions, tmp_path: Path
) -> None:
    service, guest = _service(sessions, tmp_path), await _guest(sessions)
    await service.submit_guest(guest, "a.xlsx", _book(tmp_path, "a.xlsx", 3))
    await service.submit_guest(guest, "b.xlsx", _book(tmp_path, "b.xlsx", 4))

    again = await service.submit_guest(guest, "a.xlsx", _book(tmp_path, "a2.xlsx", 6))

    assert again.created


async def test_guest_upload_is_refused_when_the_name_matches_a_public_workbook(
    sessions: Sessions, tmp_path: Path, tenant: str
) -> None:
    name = f"Sample-{uuid.uuid4().hex[:6]}.xlsx"
    await seed(sessions, tenant, [(group(2, "cement"), one_hot(0))], name=name)
    await mark_tenant_public(sessions, tenant)
    service, guest = _service(sessions, tmp_path), await _guest(sessions)

    try:
        with pytest.raises(NameTakenError):
            await service.submit_guest(guest, name, _book(tmp_path, "x.xlsx", 3))
    finally:  # public rows are visible to every tenant: leave none behind for other tests
        async with sessions.begin() as session:
            await mark_tenant_private(session, tenant)


async def test_guest_upload_is_stored_private_with_the_guest_group(
    sessions: Sessions, tmp_path: Path
) -> None:
    service, guest = _service(sessions, tmp_path), await _guest(sessions)
    submission = await service.submit_guest(guest, "a.xlsx", _book(tmp_path, "a.xlsx", 3))

    async with sessions() as session:
        workbook = await session.scalar(
            select(Workbook).where(Workbook.id == submission.workbook_id)
        )
    assert workbook is not None
    assert workbook.access_groups == GUEST_GROUPS
    assert not workbook.is_public
