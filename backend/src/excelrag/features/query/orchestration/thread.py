from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from excelrag.core.errors import ThreadNotFoundError
from excelrag.features.query.memory.turn import Thread, Turn

_NODE = "keep"


class _ThreadState(BaseModel):
    owner: str = ""
    summary: str = ""
    turns: list[Turn] = []


class ThreadMemory:
    """Short-term memory: one LangGraph checkpoint thread per conversation (ADR-0010).

    The graph has no work to do. It exists so the checkpointer stores a small state: the owner,
    a summary and the recent turns. The query state (sources, SQL results) is never saved here,
    so a restricted row-group cannot end up in memory."""

    def __init__(self, checkpointer: BaseCheckpointSaver[Any]) -> None:
        graph = StateGraph(_ThreadState)
        graph.add_node(_NODE, lambda state: {})
        graph.add_edge(START, _NODE)
        graph.add_edge(_NODE, END)
        self._checkpointer = checkpointer
        self._graph: CompiledStateGraph[_ThreadState, Any, _ThreadState, Any] = graph.compile(
            checkpointer=checkpointer
        )

    async def create(self, owner: str) -> str:
        thread_id = uuid4().hex
        await self._graph.aupdate_state(_config(thread_id), {"owner": owner}, as_node=_NODE)
        return thread_id

    async def load(self, thread_id: str, owner: str) -> Thread:
        snapshot = await self._graph.aget_state(_config(thread_id))
        values = snapshot.values
        # Unknown and foreign threads raise the same error: ids cannot be probed.
        if not values or values.get("owner") != owner:
            raise ThreadNotFoundError(thread_id)
        return Thread(owner=owner, summary=values.get("summary", ""), turns=values.get("turns", []))

    async def save(self, thread_id: str, owner: str, summary: str, turns: list[Turn]) -> None:
        await self.load(thread_id, owner)  # the owner check
        await self._graph.aupdate_state(
            _config(thread_id), {"summary": summary, "turns": turns}, as_node=_NODE
        )

    async def delete(self, thread_id: str, owner: str) -> None:
        await self.load(thread_id, owner)
        await self._checkpointer.adelete_thread(thread_id)

    async def delete_owned_by_tenant(self, tenant_id: str) -> int:
        """Delete every thread whose owner belongs to one tenant (an expired guest, ADR-0012).
        An owner is `<tenant>:<user>`; the colon stops `guest-1` matching `guest-10`."""
        owned: set[str] = set()
        async for item in self._checkpointer.alist(None):
            owner = item.checkpoint["channel_values"].get("owner", "")
            if owner.startswith(f"{tenant_id}:"):
                owned.add(item.config["configurable"]["thread_id"])
        for thread_id in owned:
            await self._checkpointer.adelete_thread(thread_id)
        return len(owned)

    async def purge(self, idle: timedelta, now: datetime | None = None) -> int:
        """Delete every thread with no new checkpoint for `idle`. Returns how many it deleted.
        The retention rule of ADR-0010: a conversation is not kept for ever. Run it from a daily
        job (`excelrag purge-threads`); it reads every checkpoint, so it is not for each request."""
        cutoff = (now or datetime.now(UTC)) - idle
        latest: dict[str, datetime] = {}
        async for item in self._checkpointer.alist(None):
            thread_id = item.config["configurable"]["thread_id"]
            stamp = datetime.fromisoformat(item.checkpoint["ts"])
            latest[thread_id] = max(stamp, latest.get(thread_id, stamp))
        stale = [thread_id for thread_id, stamp in latest.items() if stamp < cutoff]
        for thread_id in stale:
            await self._checkpointer.adelete_thread(thread_id)
        return len(stale)


def _config(thread_id: str) -> Any:
    return {"configurable": {"thread_id": thread_id}}


@asynccontextmanager
async def postgres_thread_memory(database_url: str) -> AsyncIterator[ThreadMemory]:
    """Thread memory in the app's own Postgres. `setup()` creates the checkpoint tables if they are
    missing (they belong to LangGraph, not to our Alembic migrations). The connection closes on
    exit."""
    plain = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    async with AsyncPostgresSaver.from_conn_string(plain) as saver:
        await saver.setup()
        yield ThreadMemory(saver)
