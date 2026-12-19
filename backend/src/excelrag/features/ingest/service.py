import asyncio
import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import (
    FileRejectedError,
    FileTooLargeError,
    ForbiddenGroupsError,
    GuestLimitError,
    NameTakenError,
    WorkbookNotFoundError,
)
from excelrag.core.security import Identity
from excelrag.db.models import Workbook
from excelrag.features.ingest import queue
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.ingestion.limits import IngestionLimits, check_file


@dataclass(frozen=True)
class Submission:
    workbook_id: uuid.UUID
    status: str
    created: bool  # False: the same file was uploaded before, so nothing new was queued


def _user(identity: Identity) -> SearchFilter:
    return SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups)


class IngestService:
    """Accepts an upload: checks it, stores it, queues the slow work. Does no parsing itself."""

    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        upload_dir: Path,
        limits: IngestionLimits | None = None,
        guest_max_files: int = 5,
    ) -> None:
        self._sessions = sessions
        self._upload_dir = upload_dir
        self._limits = limits or IngestionLimits()
        self._guest_max_files = guest_max_files

    @property
    def max_bytes(self) -> int:
        return self._limits.max_file_bytes

    async def list_workbooks(self, identity: Identity) -> list[Workbook]:
        async with self._sessions() as session:
            return await Repository(session).list_workbooks(_user(identity))

    async def workbook(self, identity: Identity, workbook_id: uuid.UUID) -> Workbook:
        """One file the caller may see; WorkbookNotFoundError otherwise (never a 403)."""
        async with self._sessions() as session:
            found = await Repository(session).find_visible(workbook_id, _user(identity))
        if found is None:
            raise WorkbookNotFoundError(str(workbook_id))
        return found

    async def submit_guest(self, identity: Identity, filename: str, content: bytes) -> Submission:
        """An upload by a guest (ADR-0012): private, the guest's own group, a file allowance, and
        never a name that a public sample already has."""
        name = Path(filename).name
        async with self._sessions() as session:
            repository = Repository(session)
            if await repository.public_name_exists(name):
                raise NameTakenError(f"{name} is the name of a sample file: rename your file")
            is_new_file = not await repository.has_file_name(identity.tenant_id, name)
            if is_new_file and await repository.count_file_names(identity.tenant_id) >= (
                self._guest_max_files
            ):
                raise GuestLimitError(f"a guest can have {self._guest_max_files} files at most")
        return await self.submit(identity, filename, content, None)  # None: the guest group only

    async def submit(
        self, identity: Identity, filename: str, content: bytes, access_groups: list[str] | None
    ) -> Submission:
        groups = access_groups or identity.groups
        if not set(groups) <= set(identity.groups):
            raise ForbiddenGroupsError("access groups must be groups of the uploader")
        name = Path(filename).name
        sha256 = hashlib.sha256(content).hexdigest()
        path = await self._store(content, sha256, Path(name).suffix.lower())
        async with self._sessions.begin() as session:
            repository = Repository(session)
            existing = await repository.find_by_sha(identity.tenant_id, name, sha256)
            if existing is not None:
                return Submission(existing.id, existing.status, created=False)
            workbook = await repository.create_workbook(
                tenant_id=identity.tenant_id,
                name=name,
                file_sha256=sha256,
                uploaded_by=identity.user_id,
                access_groups=groups,
            )
            await queue.enqueue(session, workbook.id, {"path": str(path)})
            return Submission(workbook.id, workbook.status, created=True)

    async def _store(self, content: bytes, sha256: str, suffix: str) -> Path:
        """Save as `<sha256><ext>` after the Phase 2 checks. A rejected file is deleted again."""
        if len(content) > self._limits.max_file_bytes:
            raise FileTooLargeError(f"file is larger than {self._limits.max_file_bytes} bytes")
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        path = self._upload_dir / f"{sha256}{suffix}"
        await asyncio.to_thread(path.write_bytes, content)
        try:
            await asyncio.to_thread(check_file, path, self._limits)
        except FileRejectedError:
            path.unlink(missing_ok=True)
            raise
        return path
