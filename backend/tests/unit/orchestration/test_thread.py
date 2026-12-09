import pytest
from langgraph.checkpoint.memory import InMemorySaver

from excelrag.core.errors import ThreadNotFoundError
from excelrag.memory.turn import Turn
from excelrag.orchestration.thread import ThreadMemory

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
