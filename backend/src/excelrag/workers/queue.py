import uuid
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from excelrag.db.models import IngestJob

# A worker that died leaves its job "processing". After this time another worker may take it.
LOCK_TIMEOUT = timedelta(minutes=10)
MAX_ATTEMPTS = 3


async def enqueue(
    session: AsyncSession, workbook_id: uuid.UUID, payload: dict[str, str]
) -> IngestJob:
    job = IngestJob(workbook_id=workbook_id, payload=payload)
    session.add(job)
    await session.flush()
    return job


async def claim(
    session: AsyncSession, max_attempts: int = MAX_ATTEMPTS, lock_timeout: timedelta = LOCK_TIMEOUT
) -> IngestJob | None:
    """Take one job. SKIP LOCKED: two workers never wait for each other or take the same job."""
    job = await session.scalar(
        select(IngestJob)
        .where(
            IngestJob.attempts < max_attempts,
            or_(
                IngestJob.state == "queued",
                (IngestJob.state == "processing")
                & (IngestJob.locked_at < func.now() - lock_timeout),
            ),
        )
        .order_by(IngestJob.id)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if job is None:
        return None
    job.state = "processing"
    job.locked_at = func.now()
    job.attempts += 1
    await session.flush()
    return job


async def finish(session: AsyncSession, job_id: int) -> None:
    job = await session.get(IngestJob, job_id, with_for_update=True)
    if job is not None:
        job.state, job.locked_at, job.error = "done", None, None


async def fail(
    session: AsyncSession, job_id: int, error: str, max_attempts: int = MAX_ATTEMPTS
) -> bool:
    """Record an error. True when the job will be tried again, False when it is out of attempts."""
    job = await session.get(IngestJob, job_id, with_for_update=True)
    if job is None:
        return False
    job.error, job.locked_at = error[:2000], None
    retry = job.attempts < max_attempts
    job.state = "queued" if retry else "failed"
    return retry
