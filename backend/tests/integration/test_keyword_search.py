import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.features.query.retrieval.keyword import PostgresKeywordIndex
from tests.integration.seed import group, one_hot, seed

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


def _filter(tenant: str, groups: tuple[str, ...] = ("finance",)) -> SearchFilter:
    return SearchFilter(tenant_id=tenant, groups=list(groups))


async def test_keyword_search_finds_exact_code_when_code_is_in_codes_column(
    sessions: Sessions, tenant: str
) -> None:
    await seed(
        sessions,
        tenant,
        [
            (group(2, "buyer Sharma Traders", codes="INV/24-25/0412"), one_hot(0)),
            (group(3, "buyer Patel Stores", codes="INV/24-25/0421"), one_hot(1)),
        ],
    )
    hits = await PostgresKeywordIndex(sessions).search(
        "INV/24-25/0412 buyer", ["INV/24-25/0412"], _filter(tenant), k=5
    )
    assert hits[0].row_start == 2  # the exact code beats the near-identical one


async def test_keyword_search_finds_words_when_question_has_no_code(
    sessions: Sessions, tenant: str
) -> None:
    await seed(
        sessions,
        tenant,
        [(group(2, "cement bags Indore godown"), one_hot(0)), (group(3, "steel rods"), one_hot(1))],
    )
    hits = await PostgresKeywordIndex(sessions).search("cement stock", [], _filter(tenant), k=5)
    assert [h.row_start for h in hits] == [2]


async def test_keyword_search_excludes_other_tenant_old_version_and_restricted_groups(
    sessions: Sessions, tenant: str
) -> None:
    await seed(sessions, tenant, [(group(2, "salary of Asha"), one_hot(0))], groups=["hr"])
    await seed(sessions, tenant, [(group(2, "salary old"), one_hot(0))], name="B.xlsx")
    await seed(sessions, tenant, [(group(2, "salary new"), one_hot(0))], name="B.xlsx")
    index = PostgresKeywordIndex(sessions)
    hits = await index.search("salary", [], _filter(tenant, ("finance",)), k=10)
    assert [h.text.rsplit(" ", 1)[-1] for h in hits] == ["new"]  # no hr row, no old version
    assert await index.search("salary", [], _filter(f"{tenant}x"), k=10) == []
    assert len(await index.search("salary", [], _filter(tenant, ("hr",)), k=10)) == 1


async def test_keyword_search_returns_nothing_when_question_has_no_known_word(
    sessions: Sessions, tenant: str
) -> None:
    await seed(sessions, tenant, [(group(2, "cement"), one_hot(0))])
    assert await PostgresKeywordIndex(sessions).search("zzzz", [], _filter(tenant), k=5) == []
