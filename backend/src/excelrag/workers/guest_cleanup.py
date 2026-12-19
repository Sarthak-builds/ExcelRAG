import asyncio
from collections.abc import Sequence
from datetime import timedelta

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.config import Settings
from excelrag.features.ingest.indexing.guest_purge import purge_guests
from excelrag.features.query.orchestration.preferences import PreferenceStore, postgres_preferences
from excelrag.features.query.orchestration.thread import ThreadMemory, postgres_thread_memory

log = structlog.get_logger()

# An entry-point module on purpose: it joins the ingest feature (rows, files) and the query feature
# (memory), and a feature may not import another feature (ADR-0011).


async def forget_guest_memory(
    tenant_ids: Sequence[str], memory: ThreadMemory, preferences: PreferenceStore
) -> None:
    """Delete the threads and preferences of expired guests. A guest's user id is its tenant id."""
    for tenant_id in tenant_ids:
        await memory.delete_owned_by_tenant(tenant_id)
        await preferences.forget(tenant_id, tenant_id)


async def cleanup_guests(settings: Settings, sessions: async_sessionmaker[AsyncSession]) -> int:
    """Delete every expired guest: rows, files and memory. Returns how many."""
    expired = await purge_guests(
        sessions,
        settings.upload_dir,
        settings.tables_dir,
        timedelta(hours=settings.guest_ttl_hours),
    )
    if expired:
        url = settings.database_url.get_secret_value()
        async with postgres_thread_memory(url) as memory, postgres_preferences(url) as preferences:
            await forget_guest_memory(expired, memory, preferences)
    return len(expired)


async def run_guest_cleanup(
    settings: Settings, sessions: async_sessionmaker[AsyncSession], interval_seconds: float = 3600
) -> None:
    """Hourly loop for the worker. A failed round is logged and tried again: it must not stop the
    ingest loop that runs beside it."""
    while True:
        try:
            deleted = await cleanup_guests(settings, sessions)
            log.info("guests_purged", deleted=deleted)
        except Exception:
            log.exception("guest_purge_failed")
        await asyncio.sleep(interval_seconds)
