from typing import Any

import httpx
from pydantic import SecretStr

from excelrag.access.rule import SearchFilter
from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.security import Identity, issue_token
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.routing.router import Router
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.features.query.services.query_service import QueryService
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM

EMBEDDER = FakeEmbedder(16)
SECRET = SecretStr("test-only-secret-that-is-not-the-public-default-01")


def _settings(**extra: Any) -> Settings:
    return Settings(
        _env_file=None, database_url=SecretStr("postgresql+psycopg://x"), jwt_secret=SECRET, **extra
    )


def _client(settings: Settings) -> httpx.AsyncClient:
    async def no_tables(user: SearchFilter) -> list[TableInfo]:
        return []

    retriever = Retriever(EMBEDDER, FakeVectorIndex([]), FakeKeywordIndex([]))
    llm = FakeLLM([])
    service = QueryService(Router(None), retriever, AnswerService(retriever, llm), llm, no_tables)
    app = create_app(settings=settings, query_service=service)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _ask(
    client: httpx.AsyncClient, identity: Identity, address: str = "9.9.9.1"
) -> httpx.Response:
    token = issue_token(SECRET, identity)
    return await client.post(
        "/v1/query",
        json={"question": "stock of bolt"},
        headers={"Authorization": f"Bearer {token}", "X-Forwarded-For": address},
    )


def _guest(number: int) -> Identity:
    return Identity(user_id=f"guest-{number}", tenant_id=f"guest-{number}", groups=["finance"])


DEMO = Identity(user_id="demo-user", tenant_id="demo", groups=["finance"])


async def _codes(
    client: httpx.AsyncClient, identity: Identity, times: int, address: str
) -> list[int]:
    return [(await _ask(client, identity, address)).status_code for _ in range(times)]


async def test_question_is_refused_with_429_when_a_guest_goes_over_the_hourly_limit() -> None:
    async with _client(_settings(demo_mode=True, guest_questions_per_hour=2)) as client:
        codes = await _codes(client, _guest(1), 3, "9.9.9.1")

    assert codes == [200, 200, 429]


async def test_question_limit_is_per_guest_when_two_guests_ask() -> None:
    async with _client(_settings(demo_mode=True, guest_questions_per_hour=1)) as client:
        first = await _codes(client, _guest(1), 2, "9.9.9.1")
        other = await _codes(client, _guest(2), 1, "9.9.9.1")

    assert (first, other) == ([200, 429], [200])


async def test_question_limit_counts_the_shared_demo_user_by_address() -> None:
    async with _client(_settings(demo_mode=True, guest_questions_per_hour=1)) as client:
        one = await _codes(client, DEMO, 2, "9.9.9.1")
        other = await _codes(client, DEMO, 1, "9.9.9.2")

    assert (one, other) == ([200, 429], [200])


async def test_question_has_no_limit_when_demo_mode_is_off() -> None:
    async with _client(_settings(demo_mode=False, guest_questions_per_hour=1)) as client:
        codes = await _codes(client, _guest(1), 3, "9.9.9.1")

    assert codes == [200, 200, 200]
