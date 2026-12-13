import pytest

from excelrag.core.errors import ThreadNotFoundError
from excelrag.features.query.memory.turn import Turn
from excelrag.features.query.orchestration.thread import postgres_thread_memory

pytestmark = pytest.mark.integration


async def test_thread_survives_restart_when_stored_in_postgres(migrated_url: str) -> None:
    turn = Turn(question="total GST in March?", answer="₹1,000 [SQL]", citations=["SQL"])
    async with postgres_thread_memory(migrated_url) as first_run:
        thread_id = await first_run.create("t1:alice")
        await first_run.save(thread_id, "t1:alice", "summary", [turn])
    # A new connection and a new ThreadMemory: what a restarted API process sees.
    async with postgres_thread_memory(migrated_url) as second_run:
        thread = await second_run.load(thread_id, "t1:alice")
        assert thread.turns == [turn]
        assert thread.summary == "summary"
        with pytest.raises(ThreadNotFoundError):
            await second_run.load(thread_id, "t1:bob")


async def test_purge_removes_idle_thread_when_stored_in_postgres(migrated_url: str) -> None:
    from datetime import timedelta

    async with postgres_thread_memory(migrated_url) as memory:
        thread_id = await memory.create("t1:alice")
        assert await memory.purge(timedelta(days=30)) == 0
        assert await memory.purge(timedelta(0)) >= 1
        with pytest.raises(ThreadNotFoundError):
            await memory.load(thread_id, "t1:alice")
