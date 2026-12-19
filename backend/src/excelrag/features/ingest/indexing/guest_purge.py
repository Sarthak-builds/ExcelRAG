import asyncio
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.guest import GUEST_PREFIX
from excelrag.db.models import Tenant, User, Workbook


async def purge_guests(
    sessions: async_sessionmaker[AsyncSession],
    upload_dir: Path,
    tables_dir: Path,
    ttl: timedelta,
    now: datetime | None = None,
) -> list[str]:
    """Delete every guest tenant older than `ttl`: rows first, then the files (ADR-0012).

    Only tenants whose id starts with `guest-` can match, so public samples and real tenants are
    never touched. Returns the ids of the deleted guests (the caller clears their memory)."""
    cutoff = (now or datetime.now(UTC)) - ttl
    async with sessions() as session:
        expired = (
            await session.scalars(
                select(Tenant.id).where(
                    Tenant.id.like(f"{GUEST_PREFIX}%"), Tenant.created_at < cutoff
                )
            )
        ).all()
    for tenant_id in expired:
        workbooks = await _delete_rows(sessions, tenant_id)
        await asyncio.to_thread(_delete_files, workbooks, tables_dir)
        await _delete_orphan_uploads(sessions, workbooks, upload_dir)
    return list(expired)


async def _delete_rows(
    sessions: async_sessionmaker[AsyncSession], tenant_id: str
) -> list[tuple[str, str]]:
    """Returns (workbook id, file sha256) of what was deleted. Chunks, tables and jobs go with
    their workbook (ON DELETE CASCADE)."""
    async with sessions.begin() as session:
        rows = (
            await session.execute(
                select(Workbook.id, Workbook.file_sha256).where(Workbook.tenant_id == tenant_id)
            )
        ).all()
        await session.execute(delete(Workbook).where(Workbook.tenant_id == tenant_id))
        await session.execute(delete(User).where(User.tenant_id == tenant_id))
        await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
    return [(str(workbook_id), sha) for workbook_id, sha in rows]


def _delete_files(workbooks: list[tuple[str, str]], tables_dir: Path) -> None:
    for workbook_id, _ in workbooks:
        shutil.rmtree(tables_dir / workbook_id, ignore_errors=True)


async def _delete_orphan_uploads(
    sessions: async_sessionmaker[AsyncSession], workbooks: list[tuple[str, str]], upload_dir: Path
) -> None:
    """An upload is stored once per file hash, so another tenant may still need it."""
    async with sessions() as session:
        for sha in {sha for _, sha in workbooks}:
            used = await session.scalar(
                select(func.count()).select_from(Workbook).where(Workbook.file_sha256 == sha)
            )
            if not used:
                await asyncio.to_thread(_unlink_upload, upload_dir, sha)


def _unlink_upload(upload_dir: Path, sha: str) -> None:
    for path in upload_dir.glob(f"{sha}.*"):
        path.unlink(missing_ok=True)
