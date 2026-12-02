import asyncio

from excelrag.workers.runner import run_worker


async def test_worker_stops_cleanly_when_cancelled() -> None:
    task = asyncio.create_task(run_worker(interval_seconds=0.01))
    await asyncio.sleep(0.05)

    task.cancel()
    await task

    assert task.done()
    assert not task.cancelled()
