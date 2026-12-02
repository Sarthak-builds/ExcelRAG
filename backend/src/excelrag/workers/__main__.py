import asyncio
import signal
import sys

from excelrag.core.config import Settings
from excelrag.core.logging import configure_logging
from excelrag.workers.runner import run_worker


async def _main() -> None:
    configure_logging(Settings().log_level)
    task = asyncio.create_task(run_worker())
    if sys.platform != "win32":
        # Docker stops a container with SIGTERM; cancel turns it into a clean stop.
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
    await task


if __name__ == "__main__":
    asyncio.run(_main())
