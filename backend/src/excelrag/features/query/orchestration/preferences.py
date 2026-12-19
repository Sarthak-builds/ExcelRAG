from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from langgraph.store.base import BaseStore
from langgraph.store.postgres.aio import AsyncPostgresStore
from pydantic import BaseModel

from excelrag.core.errors import PreferenceRejectedError
from excelrag.core.redact import find_pii

MAX_PREFERENCES = 20
MAX_LENGTH = 300


class Preference(BaseModel):
    key: str
    text: str


class PreferenceStore:
    """Long-term memory: short settings a user states ("my financial year starts in April"),
    kept per (tenant, user) in a LangGraph Store (ADR-0010). No facts about the data, no source
    text, no personal identifiers: a restricted value must never be copied into memory."""

    def __init__(self, store: BaseStore) -> None:
        self._store = store

    async def add(self, tenant_id: str, user_id: str, text: str) -> Preference:
        text = text.strip()
        if not text or len(text) > MAX_LENGTH:
            raise PreferenceRejectedError(f"a preference has 1 to {MAX_LENGTH} characters")
        if find_pii(text):
            raise PreferenceRejectedError("a preference must not hold GSTIN, PAN, email or phone")
        if len(await self.list(tenant_id, user_id)) >= MAX_PREFERENCES:
            raise PreferenceRejectedError(f"at most {MAX_PREFERENCES} preferences")
        key = uuid4().hex
        await self._store.aput(_space(tenant_id, user_id), key, {"text": text})
        return Preference(key=key, text=text)

    async def list(self, tenant_id: str, user_id: str) -> list[Preference]:
        items = await self._store.asearch(_space(tenant_id, user_id), limit=MAX_PREFERENCES + 1)
        return [Preference(key=i.key, text=i.value["text"]) for i in items]

    async def forget(self, tenant_id: str, user_id: str) -> None:
        """Delete everything stored for one user (an expired guest, ADR-0012)."""
        while items := await self._store.asearch(_space(tenant_id, user_id), limit=100):
            for item in items:
                await self._store.adelete(_space(tenant_id, user_id), item.key)

    async def delete(self, tenant_id: str, user_id: str, key: str) -> None:
        # The namespace holds the owner: a key of another user finds nothing here.
        await self._store.adelete(_space(tenant_id, user_id), key)


def _space(tenant_id: str, user_id: str) -> tuple[str, ...]:
    return ("preferences", tenant_id, user_id)


@asynccontextmanager
async def postgres_preferences(database_url: str) -> AsyncIterator[PreferenceStore]:
    plain = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    async with AsyncPostgresStore.from_conn_string(plain) as store:
        await store.setup()
        yield PreferenceStore(store)
