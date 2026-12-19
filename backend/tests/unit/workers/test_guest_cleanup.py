import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

from excelrag.core.errors import ThreadNotFoundError
from excelrag.features.query.orchestration.preferences import PreferenceStore
from excelrag.features.query.orchestration.thread import ThreadMemory
from excelrag.workers.guest_cleanup import forget_guest_memory


async def test_threads_and_preferences_of_the_expired_guests_are_forgotten_and_others_stay() -> (
    None
):
    memory, preferences = ThreadMemory(InMemorySaver()), PreferenceStore(InMemoryStore())
    gone = await memory.create("guest-1:guest-1")
    kept = await memory.create("acme:alice")
    await preferences.add("guest-1", "guest-1", "FY starts in April")
    await preferences.add("acme", "alice", "Use lakhs")

    await forget_guest_memory(["guest-1"], memory, preferences)

    assert await preferences.list("guest-1", "guest-1") == []
    assert [p.text for p in await preferences.list("acme", "alice")] == ["Use lakhs"]
    assert (await memory.load(kept, "acme:alice")).turns == []
    with pytest.raises(ThreadNotFoundError):
        await memory.load(gone, "guest-1:guest-1")


async def test_nothing_is_forgotten_when_no_guest_expired() -> None:
    memory, preferences = ThreadMemory(InMemorySaver()), PreferenceStore(InMemoryStore())
    kept = await memory.create("guest-2:guest-2")

    await forget_guest_memory([], memory, preferences)

    assert (await memory.load(kept, "guest-2:guest-2")).turns == []
