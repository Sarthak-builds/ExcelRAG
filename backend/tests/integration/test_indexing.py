import time
import uuid
from collections.abc import Sequence
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.errors import TenantMismatchError
from excelrag.db.models import Chunk, Tenant, Workbook, WorkbookTable
from excelrag.db.snapshot_column import SnapshotColumn
from excelrag.embedding.embedder import FakeEmbedder, Vector
from excelrag.features.ingest.chunking.row_group import RowGroup
from excelrag.features.ingest.indexing.records import to_records
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.indexing.versioning import index_workbook
from excelrag.features.ingest.ingestion.snapshot import TableSnapshot

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


def _group(row: int, body: str = "x") -> RowGroup:
    return RowGroup(
        sheet="Sales", table_id="t1", row_start=row, row_end=row, token_count=5,
        text=f"[Workbook: a.xlsx]\nRow {row}: {body}", codes=f"INV/{row}", lang="en", hidden=False,
    )  # fmt: skip


async def _new_version(sessions: Sessions, tenant: str, sha: str = "a" * 64) -> uuid.UUID:
    async with sessions.begin() as session:
        workbook = await Repository(session).create_workbook(
            tenant_id=tenant, name="Sales.xlsx", file_sha256=sha,
            uploaded_by=f"u-{tenant[2:]}", access_groups=["finance"],
        )  # fmt: skip
        return workbook.id


async def _publish(
    sessions: Sessions, tenant: str, groups: list[RowGroup], sha: str
) -> tuple[uuid.UUID, int]:
    workbook_id = await _new_version(sessions, tenant, sha)
    result = await index_workbook(
        sessions, FakeEmbedder(1024), tenant_id=tenant, workbook_id=workbook_id, groups=groups
    )
    return workbook_id, result.embedded


async def test_second_version_becomes_current_and_retires_first(
    sessions: Sessions, tenant: str
) -> None:
    first, _ = await _publish(sessions, tenant, [_group(2), _group(3)], "a" * 64)
    second, _ = await _publish(sessions, tenant, [_group(2), _group(3, "changed")], "b" * 64)
    async with sessions() as session:
        old, new = await session.get(Workbook, first), await session.get(Workbook, second)
        assert old is not None
        assert new is not None
        assert (old.is_current, old.effective_to is not None) == (False, True)
        assert (new.is_current, new.version, new.status) == (True, 2, "ready")
        current = await session.scalars(
            select(Chunk.workbook_id).where(Chunk.tenant_id == tenant, Chunk.is_current)
        )
        assert set(current) == {second}


async def test_unchanged_row_groups_reuse_embeddings(sessions: Sessions, tenant: str) -> None:
    _, first_embedded = await _publish(
        sessions, tenant, [_group(2), _group(3), _group(4)], "a" * 64
    )
    _, second_embedded = await _publish(
        sessions, tenant, [_group(2), _group(3), _group(4, "new")], "b" * 64
    )
    assert (first_embedded, second_embedded) == (3, 1)


class _BrokenEmbedder(FakeEmbedder):
    def embed(self, texts: Sequence[str]) -> list[Vector]:
        raise RuntimeError("model is down")


async def test_failed_indexing_keeps_old_version_current(sessions: Sessions, tenant: str) -> None:
    first, _ = await _publish(sessions, tenant, [_group(2)], "a" * 64)
    second = await _new_version(sessions, tenant, "b" * 64)
    with pytest.raises(RuntimeError, match="model is down"):
        await index_workbook(
            sessions,
            _BrokenEmbedder(1024),
            tenant_id=tenant,
            workbook_id=second,
            groups=[_group(2, "new")],
        )
    async with sessions() as session:
        old, failed = await session.get(Workbook, first), await session.get(Workbook, second)
        assert old is not None
        assert failed is not None
        assert (old.is_current, old.effective_to) == (True, None)
        assert (failed.is_current, failed.status) == (False, "failed")


async def test_upsert_refuses_workbook_of_another_tenant(sessions: Sessions, tenant: str) -> None:
    workbook_id = await _new_version(sessions, tenant)
    records = to_records([_group(2)])
    records[0].embedding = FakeEmbedder(1024).embed(["x"])[0]
    async with sessions.begin() as session:
        with pytest.raises(TenantMismatchError):
            await Repository(session).upsert("t-other", workbook_id, records)


async def test_upsert_twice_keeps_one_row_per_chunk(sessions: Sessions, tenant: str) -> None:
    workbook_id = await _new_version(sessions, tenant)
    records = to_records([_group(2)])
    records[0].embedding = FakeEmbedder(1024).embed(["x"])[0]
    for _ in range(2):
        async with sessions.begin() as session:
            await Repository(session).upsert(tenant, workbook_id, records)
    async with sessions() as session:
        count = await session.scalar(
            select(func.count()).select_from(Chunk).where(Chunk.workbook_id == workbook_id)
        )
    assert count == 1


async def test_bulk_insert_of_10k_row_groups_is_fast_enough(
    sessions: Sessions, tenant: str
) -> None:
    workbook_id = await _new_version(sessions, tenant)
    records = to_records([_group(n) for n in range(10_000)])
    vector = FakeEmbedder(1024).embed(["x"])[0]
    for record in records:
        record.embedding = vector
    started = time.perf_counter()
    async with sessions.begin() as session:
        await Repository(session).upsert(tenant, workbook_id, records)
    assert time.perf_counter() - started < 60  # generous; the real target is tuned in Phase 4
    async with sessions() as session:
        assert (
            await session.scalar(
                text("SELECT count(*) FROM chunks WHERE workbook_id = :w"), {"w": workbook_id}
            )
            == 10_000
        )


def test_tenant_model_is_importable() -> None:
    assert Tenant.__tablename__ == "tenants"


async def test_sheet_access_overrides_workbook_groups_for_that_sheet(
    sessions: Sessions, tenant: str
) -> None:
    workbook_id = await _new_version(sessions, tenant)
    groups = [_group(2), _group(3)]
    groups[1] = groups[1].model_copy(update={"sheet": "Salaries"})
    await index_workbook(
        sessions, FakeEmbedder(1024), tenant_id=tenant, workbook_id=workbook_id, groups=groups,
        sheet_access={"Salaries": ["hr"]},
    )  # fmt: skip
    async with sessions() as session:
        rows = await session.execute(
            select(Chunk.sheet, Chunk.access_groups).where(Chunk.workbook_id == workbook_id)
        )
    assert dict(rows.all()) == {"Sales": ["finance"], "Salaries": ["hr"]}


async def test_publish_makes_snapshots_current_and_retires_the_old_ones(
    sessions: Sessions, tenant: str, tmp_path: Path
) -> None:
    column = SnapshotColumn(name="item", raw="Item", canonical=None, dtype="text")

    def snap(name: str) -> TableSnapshot:
        path = str(tmp_path / f"{name}.parquet")
        return TableSnapshot(
            view_name=name,
            sheet="Sales",
            table_id="t1",
            parquet_path=path,
            n_rows=2,
            columns=[column],
        )

    first = await _new_version(sessions, tenant, "a" * 64)
    await index_workbook(sessions, FakeEmbedder(1024), tenant_id=tenant, workbook_id=first,
                         groups=[_group(2)], snapshots=[snap("sales")])  # fmt: skip
    second = await _new_version(sessions, tenant, "b" * 64)
    await index_workbook(sessions, FakeEmbedder(1024), tenant_id=tenant, workbook_id=second,
                         groups=[_group(2, "new")], snapshots=[snap("sales")])  # fmt: skip
    async with sessions() as session:
        rows = await session.execute(
            select(WorkbookTable.workbook_id, WorkbookTable.is_current).where(
                WorkbookTable.tenant_id == tenant
            )
        )
    assert dict(rows.all()) == {first: False, second: True}
