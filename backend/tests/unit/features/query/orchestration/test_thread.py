import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from excelrag.core.errors import ThreadNotFoundError
from excelrag.features.query.memory.turn import Turn
from excelrag.features.query.orchestration.thread import ThreadMemory

ALICE = "t1:alice"
BOB = "t1:bob"


def _memory() -> ThreadMemory:
    return ThreadMemory(InMemorySaver())


async def test_thread_keeps_saved_turns_when_loaded_again() -> None:
    memory = _memory()
    thread_id = await memory.create(ALICE)
    turn = Turn(question="total GST in March?", answer="₹1,000 [SQL]", citations=["SQL"])
    await memory.save(thread_id, ALICE, summary="", turns=[turn])
    thread = await memory.load(thread_id, ALICE)
    assert thread.turns == [turn]


async def test_new_thread_is_empty_when_created() -> None:
    memory = _memory()
    thread = await memory.load(await memory.create(ALICE), ALICE)
    assert thread.turns == []
    assert thread.summary == ""


async def test_load_fails_when_another_user_asks() -> None:
    memory = _memory()
    thread_id = await memory.create(ALICE)
    with pytest.raises(ThreadNotFoundError):
        await memory.load(thread_id, BOB)


async def test_load_fails_when_thread_id_is_unknown() -> None:
    with pytest.raises(ThreadNotFoundError):
        await _memory().load("nope", ALICE)


async def test_threads_stay_apart_when_one_user_has_two() -> None:
    memory = _memory()
    one, two = await memory.create(ALICE), await memory.create(ALICE)
    await memory.save(one, ALICE, summary="", turns=[Turn(question="a", answer="b")])
    assert (await memory.load(two, ALICE)).turns == []


async def test_delete_removes_thread_when_owner_asks() -> None:
    memory = _memory()
    thread_id = await memory.create(ALICE)
    await memory.delete(thread_id, ALICE)
    with pytest.raises(ThreadNotFoundError):
        await memory.load(thread_id, ALICE)


async def test_delete_fails_when_another_user_asks() -> None:
    memory = _memory()
    thread_id = await memory.create(ALICE)
    with pytest.raises(ThreadNotFoundError):
        await memory.delete(thread_id, BOB)
    assert (await memory.load(thread_id, ALICE)).owner == ALICE


async def test_purge_deletes_only_threads_idle_longer_than_the_limit() -> None:
    memory = _memory()
    old = await memory.create(ALICE)
    await asyncio.sleep(0.01)
    between = datetime.now(UTC)
    await asyncio.sleep(0.01)
    fresh = await memory.create(ALICE)
    deleted = await memory.purge(timedelta(0), now=between)
    assert deleted == 1
    with pytest.raises(ThreadNotFoundError):
        await memory.load(old, ALICE)
    assert (await memory.load(fresh, ALICE)).owner == ALICE


async def test_purge_keeps_thread_when_it_had_a_recent_turn() -> None:
    memory = _memory()
    thread_id = await memory.create(ALICE)
    await asyncio.sleep(0.01)
    between = datetime.now(UTC)
    await asyncio.sleep(0.01)
    await memory.save(thread_id, ALICE, "", [Turn(question="q", answer="a")])
    assert await memory.purge(timedelta(0), now=between) == 0


async def test_purge_deletes_nothing_when_no_thread_is_old() -> None:
    memory = _memory()
    await memory.create(ALICE)
    assert await memory.purge(timedelta(days=30)) == 0


async def test_threads_of_an_owner_prefix_are_deleted_and_other_owners_stay() -> None:
    memory = _memory()
    guest_thread = await memory.create("guest-1:guest-1")
    kept_thread = await memory.create(ALICE)

    deleted = await memory.delete_owned_by_tenant("guest-1")

    assert deleted == 1
    with pytest.raises(ThreadNotFoundError):
        await memory.load(guest_thread, "guest-1:guest-1")
    assert (await memory.load(kept_thread, ALICE)).turns == []


async def test_threads_of_a_tenant_whose_name_starts_the_same_are_not_deleted() -> None:
    memory = _memory()
    other = await memory.create("guest-10:guest-10")

    await memory.delete_owned_by_tenant("guest-1")

    assert (await memory.load(other, "guest-10:guest-10")).turns == []
