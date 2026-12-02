import asyncio

import structlog

log = structlog.get_logger()


async def run_worker(interval_seconds: float = 30.0) -> None:
    """Heartbeat loop. The real job queue comes in Phase 2.

    Returns normally on cancel: Docker sends SIGTERM, the entrypoint cancels this task,
    and a clean return means no job is left half done.
    """
    log.info("worker_started")
    try:
        while True:
            log.info("worker_heartbeat")
            await asyncio.sleep(interval_seconds)
    except asyncio.CancelledError:
        log.info("worker_stopped")
