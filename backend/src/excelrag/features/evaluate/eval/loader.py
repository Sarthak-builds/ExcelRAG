import asyncio
import hashlib
from collections.abc import Mapping, Sequence
from pathlib import Path

from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.paths import TABLES_DIR
from excelrag.db.models import Tenant, User, Workbook
from excelrag.embedding.embedder import Embedder
from excelrag.features.evaluate.eval.access_rules import CORPUS_ACCESS, WorkbookAccess
from excelrag.features.evaluate.eval.baseline_chunks import BaselineChunk, baseline_chunks
from excelrag.features.evaluate.eval.baseline_store import replace_baseline
from excelrag.features.ingest.chunking.tokens import TokenCounter
from excelrag.features.ingest.chunking.workbook import chunk_workbook
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.indexing.versioning import index_workbook
from excelrag.features.ingest.ingestion.models import ParsedWorkbook
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from excelrag.features.ingest.ingestion.snapshot import build_snapshots

EVAL_TENANT = "eval"
_USER = "eval-user"
_SHEET_FILES = ("*.xlsx", "**/*.xlsx")


class LoadedCorpus(BaseModel):
    keys: dict[str, str]  # workbook id -> file path as the eval labels write it


def _files(directory: Path) -> list[Path]:
    """Top-level files first, then folders (`v2/`): the folder file is the newer version."""
    found = {p for pattern in _SHEET_FILES for p in directory.glob(pattern)}
    return sorted(found, key=lambda p: (len(p.relative_to(directory).parts), p.as_posix()))


async def _reset(sessions: async_sessionmaker[AsyncSession], tenant_id: str) -> None:
    """Make sure the tenant and its user exist, and remove the tenant's workbooks."""
    async with sessions.begin() as session:
        await session.execute(
            insert(Tenant).values(id=tenant_id, name=tenant_id).on_conflict_do_nothing()
        )
        await session.execute(
            insert(User)
            .values(id=_user_id(tenant_id), tenant_id=tenant_id, email=f"{tenant_id}@eval.local",
                    groups=["finance", "hr"])
            .on_conflict_do_nothing()
        )  # fmt: skip
        await session.execute(delete(Workbook).where(Workbook.tenant_id == tenant_id))


def _user_id(tenant_id: str) -> str:
    return f"{_USER}-{tenant_id}"


async def load_corpus(
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    counter: TokenCounter,
    directory: Path,
    *,
    tenant_id: str = EVAL_TENANT,
    budget: int = 400,
    overlap: int = 1,
    tables_dir: Path | None = None,
    access: Mapping[str, WorkbookAccess] = CORPUS_ACCESS,
) -> LoadedCorpus:
    """Index every workbook under `directory` for the eval, through the service functions."""
    await _reset(sessions, tenant_id)
    keys: dict[str, str] = {}
    baseline: list[BaselineChunk] = []
    for path in _files(directory):
        key = path.relative_to(directory).as_posix()
        rule = access.get(path.name, WorkbookAccess())
        parsed: ParsedWorkbook = await asyncio.to_thread(parse_workbook, path)
        parsed = parsed.model_copy(update={"file_name": path.name})
        async with sessions.begin() as session:
            workbook = await Repository(session).create_workbook(
                tenant_id=tenant_id, name=path.name, file_sha256=_sha(path),
                uploaded_by=_user_id(tenant_id), access_groups=rule.groups,
            )  # fmt: skip
        groups = chunk_workbook(parsed, counter=counter, budget=budget, overlap=overlap)
        snapshots = await asyncio.to_thread(
            build_snapshots, parsed, (tables_dir or TABLES_DIR) / str(workbook.id)
        )
        await index_workbook(
            sessions, embedder, tenant_id=tenant_id, workbook_id=workbook.id, groups=groups,
            sheet_access=rule.sheets, snapshots=snapshots,
        )  # fmt: skip
        keys[str(workbook.id)] = key
        baseline += baseline_chunks(parsed, key, counter=counter)
    vectors = await _embed(embedder, [c.text for c in baseline])
    await replace_baseline(sessions, baseline, vectors)
    return LoadedCorpus(keys=keys)


async def _embed(embedder: Embedder, texts: Sequence[str]) -> list[list[float]]:
    return await asyncio.to_thread(embedder.embed, list(texts)) if texts else []


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
