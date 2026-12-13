import asyncio
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.errors import WorkbookNotFoundError
from excelrag.db.models import Chunk, Workbook, WorkbookTable
from excelrag.embedding.embedder import Embedder
from excelrag.features.ingest.chunking.row_group import RowGroup
from excelrag.features.ingest.indexing.records import ChunkRecord, to_records
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.ingestion.snapshot import TableSnapshot


@dataclass(frozen=True)
class IndexResult:
    total: int  # row-groups stored
    embedded: int  # row-groups that needed a new embedding (the rest reused an old one)


async def publish(session: AsyncSession, workbook_id: uuid.UUID) -> None:
    """Make a version current and retire the old one in ONE transaction (architecture §6.2).

    The caller commits. There is never a moment with two current versions, or with none.
    The partial unique index `workbooks_one_current` is the safety net behind this.
    """
    new = await session.get(Workbook, workbook_id, with_for_update=True)
    if new is None:
        raise WorkbookNotFoundError(str(workbook_id))
    old_ids = (
        await session.scalars(
            select(Workbook.id)
            .where(
                Workbook.tenant_id == new.tenant_id,
                Workbook.name == new.name,
                Workbook.is_current,
                Workbook.id != new.id,
            )
            .with_for_update()
        )
    ).all()
    if old_ids:
        retired = {"is_current": False, "effective_to": func.now()}
        await session.execute(update(Workbook).where(Workbook.id.in_(old_ids)).values(**retired))
        await session.execute(update(Chunk).where(Chunk.workbook_id.in_(old_ids)).values(**retired))
        await session.execute(
            update(WorkbookTable)
            .where(WorkbookTable.workbook_id.in_(old_ids))
            .values(is_current=False)
        )
    new.is_current = True
    new.status = "ready"
    await session.flush()
    await session.execute(update(Chunk).where(Chunk.workbook_id == new.id).values(is_current=True))
    await session.execute(
        update(WorkbookTable).where(WorkbookTable.workbook_id == new.id).values(is_current=True)
    )


async def _with_embeddings(
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    tenant_id: str,
    workbook_id: uuid.UUID,
    records: list[ChunkRecord],
) -> int:
    """Fill `record.embedding`. A hash seen in the current version reuses its embedding."""
    async with sessions() as session:
        repository = Repository(session)
        workbook = await repository.get_workbook(workbook_id)
        known = await repository.current_embeddings(tenant_id, workbook.name)
    missing = {r.content_hash: r.group.text for r in records if r.content_hash not in known}
    if missing:  # model work is sync: a thread keeps the event loop free
        vectors = await asyncio.to_thread(embedder.embed, list(missing.values()))
        known.update(zip(missing, vectors, strict=True))
    for record in records:
        record.embedding = known[record.content_hash]
    return len(missing)


async def index_workbook(
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    *,
    tenant_id: str,
    workbook_id: uuid.UUID,
    groups: Sequence[RowGroup],
    sheet_access: Mapping[str, Sequence[str]] | None = None,
    snapshots: Sequence[TableSnapshot] = (),
) -> IndexResult:
    """Embed what is new, store every row-group, then publish.

    Until `publish` commits, the new chunks have `is_current=false`, so a failure at any step
    leaves the old version current. The workbook is then marked `failed`.
    `sheet_access` gives a sheet its own access groups (a restricted sheet in an open workbook).
    """
    records = to_records(list(groups))
    try:
        embedded = await _with_embeddings(sessions, embedder, tenant_id, workbook_id, records)
        async with sessions.begin() as session:
            repository = Repository(session)
            await repository.upsert(tenant_id, workbook_id, records, sheet_access)
            await repository.add_tables(tenant_id, workbook_id, snapshots, sheet_access)
            await publish(session, workbook_id)
    except Exception:
        async with sessions.begin() as session:
            await session.execute(
                update(Workbook).where(Workbook.id == workbook_id).values(status="failed")
            )
        raise
    return IndexResult(total=len(records), embedded=embedded)
