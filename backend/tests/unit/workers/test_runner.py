import asyncio

from excelrag.workers.runner import run_worker


async def test_worker_stops_cleanly_when_cancelled() -> None:
    async def idle() -> bool:
        return False

    task = asyncio.create_task(run_worker(idle, interval_seconds=0.01))
    await asyncio.sleep(0.05)

    task.cancel()
    await task

    assert task.done()
    assert not task.cancelled()


async def test_worker_asks_again_at_once_when_step_did_work() -> None:
    calls = 0

    async def busy() -> bool:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0)  # a real step awaits the database, so the loop gets control
        return True

    task = asyncio.create_task(run_worker(busy, interval_seconds=60))
    await asyncio.sleep(0.05)
    task.cancel()
    await task

    assert calls > 3
