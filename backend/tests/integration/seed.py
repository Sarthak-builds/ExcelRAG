"""Put row-groups with chosen vectors into the database, as a published workbook version."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.embedding.embedder import Vector
from excelrag.features.ingest.chunking.row_group import RowGroup
from excelrag.features.ingest.indexing.records import to_records
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.indexing.versioning import publish

DIMENSIONS = 1024


def one_hot(position: int) -> Vector:
    vector = [0.0] * DIMENSIONS
    vector[position % DIMENSIONS] = 1.0
    return vector


def group(row: int, text: str, codes: str = "", sheet: str = "Sales") -> RowGroup:
    return RowGroup(
        sheet=sheet, table_id="t1", row_start=row, row_end=row, token_count=5,
        text=f"[Workbook: a.xlsx]\nRow {row}: {text}", codes=codes, lang="en", hidden=False,
    )  # fmt: skip


async def seed(
    sessions: async_sessionmaker[AsyncSession],
    tenant: str,
    items: Sequence[tuple[RowGroup, Vector]],
    *,
    name: str = "Sales.xlsx",
    groups: Sequence[str] = ("finance",),
    current: bool = True,
    sha: str | None = None,
) -> uuid.UUID:
    async with sessions.begin() as session:
        repository = Repository(session)
        workbook = await repository.create_workbook(
            tenant_id=tenant, name=name, file_sha256=sha or uuid.uuid4().hex + "0" * 32,
            uploaded_by=f"u-{tenant[2:]}", access_groups=list(groups),
        )  # fmt: skip
        records = to_records([g for g, _ in items])
        for record, (_, vector) in zip(records, items, strict=True):
            record.embedding = vector
        await repository.upsert(tenant, workbook.id, records)
        if current:
            await publish(session, workbook.id)
        return workbook.id
