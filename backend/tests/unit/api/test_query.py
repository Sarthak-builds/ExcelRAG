import json

import httpx
from pydantic import SecretStr

from excelrag.access.rule import SearchFilter
from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import Identity, issue_token
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.routing.router import Router
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.features.query.services.query_service import QueryService
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.base import LLMClient
from excelrag.llm.fake import FakeLLM

EMBEDDER = FakeEmbedder(16)
SETTINGS = Settings(_env_file=None, database_url=SecretStr("postgresql+psycopg://x"))
FINANCE = Identity(user_id="u1", tenant_id="acme", groups=["finance"])
REPLY = json.dumps(
    {"answer": "Stock is 2837 [S1]", "declined": False, "decline_reason": None,
     "claims": [{"text": "stock", "sources": ["S1"], "values": ["2837"]}]}
)  # fmt: skip


def _entry(n: int, text: str, groups: list[str]) -> FakeEntry:
    hit = Hit(chunk_id=f"c{n}", workbook_id="w", workbook_name="Stock.xlsx", sheet="Stock",
              row_start=n, row_end=n, text=text, version=1, score=0.0)  # fmt: skip
    return FakeEntry(hit=hit, vector=EMBEDDER.embed([text])[0], tenant_id="acme",
                     access_groups=groups, is_current=True)  # fmt: skip


def _query_service(retriever: Retriever, llm: LLMClient) -> QueryService:
    async def no_tables(user: SearchFilter) -> list[TableInfo]:
        return []

    return QueryService(Router(None), retriever, AnswerService(retriever, llm), llm, no_tables)


def _client(llm: FakeLLM, entries: list[FakeEntry]) -> httpx.AsyncClient:
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    app = create_app(settings=SETTINGS, query_service=_query_service(retriever, llm))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def _auth(identity: Identity = FINANCE) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_token(SETTINGS.jwt_secret, identity)}"}


async def test_query_returns_answer_and_sources_when_token_is_valid() -> None:
    entries = [_entry(12, "Row 12: Item: Bolt | Stock: 2837", ["finance"])]
    async with _client(FakeLLM([REPLY]), entries) as client:
        response = await client.post(
            "/v1/query", json={"question": "stock of bolt"}, headers=_auth()
        )
    body = response.json()
    assert response.status_code == 200
    assert body["answer"] == "Stock is 2837 [S1]"
    assert body["sources"][0]["label"] == "S1"
    assert (body["sources"][0]["row_start"], body["declined"]) == (12, False)


async def test_query_returns_401_when_token_is_missing() -> None:
    async with _client(FakeLLM([]), []) as client:
        response = await client.post("/v1/query", json={"question": "stock"})
    assert response.status_code == 401


async def test_query_uses_groups_of_the_token_not_of_the_body() -> None:
    secret = _entry(5, "Row 5: Employee: Ramesh | Salary: 54341.70", ["hr"])
    async with _client(FakeLLM([]), [secret]) as client:
        response = await client.post(
            "/v1/query",
            json={"question": "salary of Ramesh", "groups": ["hr"], "tenant_id": "acme"},
            headers=_auth(),
        )
    body = response.json()
    assert (body["declined"], body["decline_reason"]) == (True, "no_sources")
    assert body["sources"] == []


async def test_query_returns_503_when_no_model_is_configured() -> None:
    app = create_app(settings=SETTINGS)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/v1/query", json={"question": "q"}, headers=_auth())
    assert response.status_code == 503


async def test_query_degrades_to_a_decline_when_the_model_service_fails() -> None:
    from excelrag.core.errors import LLMError

    class Down:
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            raise LLMError("service unavailable")

    entries = [_entry(12, "Row 12: Item: Bolt | Stock: 2837", ["finance"])]
    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    app = create_app(settings=SETTINGS, query_service=_query_service(retriever, Down()))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/query", json={"question": "stock of bolt"}, headers=_auth()
        )
    assert response.status_code == 200  # graceful degradation, not a 502
    assert response.json()["decline_reason"] == "model_unavailable"


def _threaded_client(llm: FakeLLM, entries: list[FakeEntry]) -> httpx.AsyncClient:
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.store.memory import InMemoryStore

    from excelrag.features.query.orchestration.preferences import PreferenceStore
    from excelrag.features.query.orchestration.thread import ThreadMemory
    from excelrag.features.query.services.conversation_service import ConversationService

    retriever = Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    service = _query_service(retriever, llm)
    likes = PreferenceStore(InMemoryStore())
    talk = ConversationService(service, ThreadMemory(InMemorySaver()), likes, llm)
    app = create_app(
        settings=SETTINGS, query_service=service, conversation_service=talk, preferences=likes
    )
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_query_returns_thread_id_when_memory_is_on() -> None:
    entries = [_entry(12, "Row 12: Item: Bolt | Stock: 2837", ["finance"])]
    async with _threaded_client(FakeLLM([REPLY]), entries) as client:
        response = await client.post(
            "/v1/query", json={"question": "stock of bolt"}, headers=_auth()
        )
    assert response.status_code == 200
    assert response.json()["thread_id"]


async def test_query_returns_404_when_thread_belongs_to_another_user() -> None:
    entries = [_entry(12, "Row 12: Item: Bolt | Stock: 2837", ["finance"])]
    other = Identity(user_id="u2", tenant_id="acme", groups=["finance"])
    async with _threaded_client(FakeLLM([REPLY]), entries) as client:
        first = await client.post("/v1/query", json={"question": "stock of bolt"}, headers=_auth())
        thread_id = first.json()["thread_id"]
        stolen = await client.post(
            "/v1/query", json={"question": "again", "thread_id": thread_id}, headers=_auth(other)
        )
        deleted = await client.delete(f"/v1/threads/{thread_id}", headers=_auth(other))
    assert stolen.status_code == 404
    assert deleted.status_code == 404


async def test_query_returns_503_when_thread_id_is_sent_and_memory_is_off() -> None:
    async with _client(FakeLLM([]), []) as client:
        response = await client.post(
            "/v1/query", json={"question": "q", "thread_id": "abc"}, headers=_auth()
        )
    assert response.status_code == 503


async def test_preferences_are_added_listed_and_deleted_per_user() -> None:
    other = Identity(user_id="u2", tenant_id="acme", groups=["finance"])
    async with _threaded_client(FakeLLM([]), []) as client:
        made = await client.post(
            "/v1/memories", json={"text": "FY starts in April"}, headers=_auth()
        )
        mine = await client.get("/v1/memories", headers=_auth())
        theirs = await client.get("/v1/memories", headers=_auth(other))
        await client.delete(f"/v1/memories/{made.json()['key']}", headers=_auth())
        gone = await client.get("/v1/memories", headers=_auth())
    assert made.status_code == 201
    assert [p["text"] for p in mine.json()] == ["FY starts in April"]
    assert theirs.json() == []
    assert gone.json() == []


async def test_preference_returns_422_when_it_holds_a_gstin() -> None:
    async with _threaded_client(FakeLLM([]), []) as client:
        response = await client.post(
            "/v1/memories", json={"text": "mine is 27AAPFU0939F1ZV"}, headers=_auth()
        )
    assert response.status_code == 422
