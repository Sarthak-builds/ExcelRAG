import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.db.models import Tenant
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.evaluate.eval.loader import load_corpus
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.ingest.indexing.public_samples import mark_tenant_public
from excelrag.features.ingest.indexing.repository import Repository
from excelrag.features.query.retrieval.keyword import PostgresKeywordIndex
from excelrag.features.query.retrieval.vector import PostgresVectorIndex
from excelrag.features.query.sql.catalog import permitted_tables
from tests.integration.seed import group, one_hot, seed

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture(autouse=True)
async def _no_public_rows_left(sessions: Sessions) -> AsyncIterator[None]:
    """Public rows are visible to every tenant. The test database is shared, so a test that makes
    rows public must make them private again, or the isolation tests of other files see them."""
    yield
    async with sessions.begin() as session:
        for table in ("workbooks", "chunks", "workbook_tables"):
            await session.execute(text(f"UPDATE {table} SET is_public = false"))


async def _guest_tenant(sessions: Sessions) -> str:
    guest = f"guest-{uuid.uuid4().hex[:8]}"
    async with sessions.begin() as session:
        session.add(Tenant(id=guest, name=guest))
    return guest


def _word() -> str:
    # The test database lives for the whole session and public rows are visible to every tenant:
    # a word of its own keeps one test from finding the rows of another.
    return f"cement{uuid.uuid4().hex[:10]}"


async def _search(sessions: Sessions, user: SearchFilter, word: str) -> list[int]:
    hits = await PostgresKeywordIndex(sessions).search(word, [], user, k=5)
    return [h.row_start for h in hits]


async def test_guest_cannot_search_rows_of_another_tenant_when_they_are_not_public(
    sessions: Sessions, tenant: str
) -> None:
    word = _word()
    await seed(sessions, tenant, [(group(2, f"{word} bags Indore godown"), one_hot(0))])
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    assert await _search(sessions, guest, word) == []


async def test_guest_finds_rows_of_another_tenant_when_the_tenant_is_marked_public(
    sessions: Sessions, tenant: str
) -> None:
    word = _word()
    await seed(sessions, tenant, [(group(2, f"{word} bags Indore godown"), one_hot(0))])
    await mark_tenant_public(sessions, tenant)
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    assert await _search(sessions, guest, word) == [2]


async def test_guest_cannot_search_public_rows_when_the_row_group_is_restricted(
    sessions: Sessions, tenant: str
) -> None:
    word = _word()
    await seed(
        sessions, tenant, [(group(2, f"{word} bags Indore godown"), one_hot(0))], groups=("hr",)
    )
    await mark_tenant_public(sessions, tenant)
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    assert await _search(sessions, guest, word) == []


async def test_guest_lists_public_workbooks_and_not_the_private_ones(
    sessions: Sessions, tenant: str
) -> None:
    public_id = await seed(sessions, tenant, [(group(2, "cement"), one_hot(0))], name="Public.xlsx")
    await mark_tenant_public(sessions, tenant)
    private_id = await seed(sessions, tenant, [(group(2, "steel"), one_hot(1))], name="Mine.xlsx")
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    async with sessions() as session:
        seen = {w.id for w in await Repository(session).list_workbooks(guest)}
    assert public_id in seen
    assert private_id not in seen


async def test_guest_finds_public_rows_by_vector_and_not_private_ones(
    sessions: Sessions, tenant: str
) -> None:
    position = 500 + uuid.uuid4().int % 500  # a direction of its own, see `_word`
    await seed(sessions, tenant, [(group(2, "stock of bags"), one_hot(position))])
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    index = PostgresVectorIndex(sessions)
    assert all(h.score < 0.99 for h in await index.search(one_hot(position), guest, k=3))
    await mark_tenant_public(sessions, tenant)
    hits = await index.search(one_hot(position), guest, k=1)
    assert hits[0].score == pytest.approx(1.0)


async def test_guest_gets_a_sql_view_of_a_public_table_and_not_of_a_private_one(
    sessions: Sessions, tmp_path: Path
) -> None:
    owner = f"pub-{uuid.uuid4().hex[:8]}"
    _write_book(tmp_path / "Ledger_Public.xlsx")
    await load_corpus(
        sessions, FakeEmbedder(1024), WhitespaceCounter(), tmp_path,
        tenant_id=owner, tables_dir=tmp_path / "tables",
    )  # fmt: skip
    guest = SearchFilter(tenant_id=await _guest_tenant(sessions), groups=["finance"])
    before = await permitted_tables(sessions, guest, tmp_path / "tables")
    assert "ledger_public__vouchers" not in {t.view_name for t in before}
    await mark_tenant_public(sessions, owner)
    after = await permitted_tables(sessions, guest, tmp_path / "tables")
    assert "ledger_public__vouchers" in {t.view_name for t in after}


def _write_book(path: Path) -> None:
    book = Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.title = "Vouchers"
    sheet.append(["Item", "Amount"])
    sheet.append(["a", 100])
    book.save(path)
