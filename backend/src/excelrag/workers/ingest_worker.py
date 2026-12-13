import asyncio
import uuid
from pathlib import Path

import structlog
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.db.models import Workbook
from excelrag.embedding.embedder import Embedder
from excelrag.features.ingest import queue
from excelrag.features.ingest.chunking.tokens import TokenCounter
from excelrag.features.ingest.chunking.workbook import chunk_workbook
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.ingest.indexing.versioning import index_workbook
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from excelrag.features.ingest.ingestion.snapshot import build_snapshots

log = structlog.get_logger()


async def _set_status(
    sessions: async_sessionmaker[AsyncSession], workbook_id: uuid.UUID, status: str
) -> None:
    async with sessions.begin() as session:
        await session.execute(
            update(Workbook).where(Workbook.id == workbook_id).values(status=status)
        )


async def process_next(
    sessions: async_sessionmaker[AsyncSession],
    embedder: Embedder,
    counter: TokenCounter,
    *,
    budget: int,
    overlap: int,
    tables_dir: Path,
    max_attempts: int = queue.MAX_ATTEMPTS,
) -> bool:
    """Take one job and run it. False when the queue is empty."""
    async with sessions.begin() as session:
        job = await queue.claim(session, max_attempts)
        if job is None:
            return False
        job_id, workbook_id, path = job.id, job.workbook_id, Path(job.payload["path"])
        workbook = await Repository(session).get_workbook(workbook_id)
        tenant_id, file_name = workbook.tenant_id, workbook.name
    await _set_status(sessions, workbook_id, "processing")
    try:
        parsed = await asyncio.to_thread(parse_workbook, path)
        parsed = parsed.model_copy(update={"file_name": file_name})
        groups = chunk_workbook(parsed, counter=counter, budget=budget, overlap=overlap)
        snapshots = await asyncio.to_thread(
            build_snapshots, parsed, tables_dir / str(workbook_id)
        )  # a failed snapshot fails the job: chunks and tables never disagree
        await index_workbook(
            sessions, embedder, tenant_id=tenant_id, workbook_id=workbook_id, groups=groups,
            snapshots=snapshots,
        )  # fmt: skip
    except Exception as error:  # noqa: BLE001 - a bad file must not stop the worker; the error is stored
        log.warning("ingest_failed", job_id=job_id, error=str(error))
        async with sessions.begin() as session:
            retry = await queue.fail(session, job_id, str(error), max_attempts)
        await _set_status(sessions, workbook_id, "queued" if retry else "failed")
        return True
    async with sessions.begin() as session:
        await queue.finish(session, job_id)
    log.info("ingest_done", job_id=job_id, workbook_id=str(workbook_id))
    return True
