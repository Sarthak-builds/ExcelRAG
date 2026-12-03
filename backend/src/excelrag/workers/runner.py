import asyncio
from collections.abc import Awaitable, Callable

import structlog

log = structlog.get_logger()

Step = Callable[[], Awaitable[bool]]  # True = did work, so ask again at once


async def run_worker(step: Step, interval_seconds: float = 2.0) -> None:
    """Poll loop: run `step`; when it finds no work, wait `interval_seconds`.

    Returns normally on cancel: Docker sends SIGTERM, the entrypoint cancels this task,
    and a clean return means no job is left half done.
    """
    log.info("worker_started")
    try:
        while True:
            if not await step():
                await asyncio.sleep(interval_seconds)
    except asyncio.CancelledError:
        log.info("worker_stopped")
