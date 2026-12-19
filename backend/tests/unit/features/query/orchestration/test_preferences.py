import pytest
from langgraph.store.memory import InMemoryStore

from excelrag.core.errors import PreferenceRejectedError
from excelrag.features.query.orchestration.preferences import MAX_PREFERENCES, PreferenceStore

ALICE = ("t1", "alice")
BOB = ("t1", "bob")


def _store() -> PreferenceStore:
    return PreferenceStore(InMemoryStore())


async def test_preference_is_listed_when_added() -> None:
    store = _store()
    saved = await store.add(*ALICE, "My financial year starts in April")
    assert [p.text for p in await store.list(*ALICE)] == ["My financial year starts in April"]
    assert saved.key


async def test_preferences_stay_apart_when_two_users_save() -> None:
    store = _store()
    await store.add(*ALICE, "FY starts in April")
    assert await store.list(*BOB) == []


async def test_preference_is_gone_when_deleted() -> None:
    store = _store()
    saved = await store.add(*ALICE, "FY starts in April")
    await store.delete(*ALICE, saved.key)
    assert await store.list(*ALICE) == []


async def test_delete_keeps_other_users_preference_when_key_is_theirs() -> None:
    store = _store()
    saved = await store.add(*ALICE, "FY starts in April")
    await store.delete(*BOB, saved.key)
    assert len(await store.list(*ALICE)) == 1


@pytest.mark.parametrize(
    "text",
    ["", "   ", "x" * 301, "my GSTIN is 27AAPFU0939F1ZV", "mail me at a@b.com"],
)
async def test_preference_is_rejected_when_empty_long_or_personal(text: str) -> None:
    with pytest.raises(PreferenceRejectedError):
        await _store().add(*ALICE, text)


async def test_preference_is_rejected_when_user_has_too_many() -> None:
    store = _store()
    for n in range(MAX_PREFERENCES):
        await store.add(*ALICE, f"preference {n}")
    with pytest.raises(PreferenceRejectedError):
        await store.add(*ALICE, "one more")


async def test_all_preferences_of_a_user_are_deleted_when_the_user_is_forgotten() -> None:
    store = _store()
    await store.add(*ALICE, "FY starts in April")
    await store.add(*ALICE, "Use lakhs")
    await store.add(*BOB, "Use crores")

    await store.forget(*ALICE)

    assert await store.list(*ALICE) == []
    assert [p.text for p in await store.list(*BOB)] == ["Use crores"]
