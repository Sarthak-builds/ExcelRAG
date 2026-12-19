import uuid
from collections.abc import Mapping, Sequence
from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from excelrag.access.rule import SearchFilter, workbook_visible
from excelrag.core.errors import TenantMismatchError, WorkbookNotFoundError
from excelrag.db.models import Chunk, Workbook, WorkbookTable
from excelrag.embedding.embedder import Vector
from excelrag.features.ingest.indexing.records import ChunkRecord, chunk_id
from excelrag.features.ingest.ingestion.snapshot import TableSnapshot

_BATCH = 1000


class Repository:
    """Writes and reads workbooks and chunks. Every method takes the tenant from the caller."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_workbook(
        self,
        *,
        tenant_id: str,
        name: str,
        file_sha256: str,
        uploaded_by: str,
        access_groups: Sequence[str],
    ) -> Workbook:
        """A new, not yet current version: the number is the highest so far plus one."""
        latest = await self._session.scalar(
            select(Workbook.version)
            .where(Workbook.tenant_id == tenant_id, Workbook.name == name)
            .order_by(Workbook.version.desc())
            .limit(1)
        )
        workbook = Workbook(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name=name,
            file_sha256=file_sha256,
            version=(latest or 0) + 1,
            effective_from=date.today(),
            uploaded_by=uploaded_by,
            access_groups=list(access_groups),
        )
        self._session.add(workbook)
        await self._session.flush()
        return workbook

    async def list_workbooks(self, user: SearchFilter, limit: int = 200) -> list[Workbook]:
        """The files the caller may see, newest first. The access rule is in the query
        (CLAUDE.md §10, `access/rule.py`)."""
        result = await self._session.scalars(
            select(Workbook)
            .where(workbook_visible(Workbook, user))
            .order_by(Workbook.created_at.desc())
            .limit(limit)
        )
        return list(result)

    async def count_file_names(self, tenant_id: str) -> int:
        """How many different file names a tenant has (a new version is not a new file)."""
        count = await self._session.scalar(
            select(func.count(func.distinct(Workbook.name))).where(Workbook.tenant_id == tenant_id)
        )
        return count or 0

    async def has_file_name(self, tenant_id: str, name: str) -> bool:
        found = await self._session.scalar(
            select(Workbook.id)
            .where(Workbook.tenant_id == tenant_id, Workbook.name == name)
            .limit(1)
        )
        return found is not None

    async def public_name_exists(self, name: str) -> bool:
        """True when a current public sample has this name (the SQL view names would clash)."""
        found = await self._session.scalar(
            select(Workbook.id)
            .where(Workbook.is_public, Workbook.is_current, Workbook.name == name)
            .limit(1)
        )
        return found is not None

    async def find_visible(self, workbook_id: uuid.UUID, user: SearchFilter) -> Workbook | None:
        """One file by id, or None when it does not exist or the caller may not see it. The two
        look the same on purpose: an unseen file must not be told apart from a missing one."""
        return await self._session.scalar(
            select(Workbook).where(Workbook.id == workbook_id, workbook_visible(Workbook, user))
        )

    async def find_by_sha(self, tenant_id: str, name: str, file_sha256: str) -> Workbook | None:
        return await self._session.scalar(
            select(Workbook).where(
                Workbook.tenant_id == tenant_id,
                Workbook.name == name,
                Workbook.file_sha256 == file_sha256,
                Workbook.status != "failed",
            )
        )

    async def get_workbook(self, workbook_id: uuid.UUID) -> Workbook:
        workbook = await self._session.get(Workbook, workbook_id)
        if workbook is None:
            raise WorkbookNotFoundError(str(workbook_id))
        return workbook

    async def current_embeddings(self, tenant_id: str, name: str) -> dict[str, Vector]:
        """Embeddings of the current version by content hash: unchanged row-groups reuse them."""
        rows = await self._session.execute(
            select(Chunk.content_hash, Chunk.embedding).where(
                Chunk.tenant_id == tenant_id,
                Chunk.workbook_name == name,
                Chunk.is_current,
            )
        )
        return {h: [float(x) for x in vector] for h, vector in rows}

    async def upsert(
        self,
        tenant_id: str,
        workbook_id: uuid.UUID,
        records: Sequence[ChunkRecord],
        sheet_access: Mapping[str, Sequence[str]] | None = None,
    ) -> int:
        """Insert chunks of a workbook; the same chunk id again replaces the row (a retry).

        The caller names its tenant: a workbook of another tenant is refused, not written to.
        """
        workbook = await self.get_workbook(workbook_id)
        if workbook.tenant_id != tenant_id:
            raise TenantMismatchError(f"workbook {workbook_id} belongs to another tenant")
        values = [self._values(workbook, record, sheet_access or {}) for record in records]
        for start in range(0, len(values), _BATCH):
            statement = insert(Chunk).values(values[start : start + _BATCH])
            await self._session.execute(
                statement.on_conflict_do_update(
                    index_elements=[Chunk.id],
                    set_={
                        "text": statement.excluded.text,
                        "content_hash": statement.excluded.content_hash,
                        "embedding": statement.excluded.embedding,
                        "token_count": statement.excluded.token_count,
                        "codes": statement.excluded.codes,
                    },
                )
            )
        return len(values)

    async def add_tables(
        self,
        tenant_id: str,
        workbook_id: uuid.UUID,
        snapshots: Sequence[TableSnapshot],
        sheet_access: Mapping[str, Sequence[str]] | None = None,
    ) -> int:
        """Record the Parquet snapshots of a workbook (not current until `publish`)."""
        workbook = await self.get_workbook(workbook_id)
        if workbook.tenant_id != tenant_id:
            raise TenantMismatchError(f"workbook {workbook_id} belongs to another tenant")
        await self._session.execute(
            delete(WorkbookTable).where(WorkbookTable.workbook_id == workbook_id)
        )  # a retry writes them again
        for snapshot in snapshots:
            groups = (sheet_access or {}).get(snapshot.sheet, workbook.access_groups)
            self._session.add(
                WorkbookTable(
                    tenant_id=tenant_id,
                    workbook_id=workbook_id,
                    workbook_name=workbook.name,
                    version=workbook.version,
                    view_name=snapshot.view_name,
                    sheet=snapshot.sheet,
                    table_id=snapshot.table_id,
                    parquet_path=snapshot.parquet_path,
                    n_rows=snapshot.n_rows,
                    columns=[c.model_dump() for c in snapshot.columns],
                    access_groups=list(groups),
                )
            )
        await self._session.flush()
        return len(snapshots)

    @staticmethod
    def _values(
        workbook: Workbook, record: ChunkRecord, sheet_access: Mapping[str, Sequence[str]]
    ) -> dict[str, object]:
        if record.embedding is None:
            raise ValueError("record has no embedding")
        g = record.group
        return {
            "id": chunk_id(str(workbook.id), workbook.version, record),
            "tenant_id": workbook.tenant_id,
            "workbook_id": workbook.id,
            "workbook_name": workbook.name,
            "version": workbook.version,
            "effective_from": workbook.effective_from,
            "is_current": False,  # only `Versioning.publish` makes a version current
            "sheet": g.sheet,
            "table_id": g.table_id,
            "row_start": g.row_start,
            "row_end": g.row_end,
            "kind": g.kind,
            "hidden": g.hidden,
            "access_groups": list(sheet_access.get(g.sheet, workbook.access_groups)),
            "codes": g.codes,
            "lang": g.lang,
            "token_count": g.token_count,
            "content_hash": record.content_hash,
            "text": g.text,
            "embedding": record.embedding,
        }
