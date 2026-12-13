import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.vector import PostgresVectorIndex
from tests.integration.seed import group, one_hot, seed

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


def _filter(tenant: str, groups: tuple[str, ...] = ("finance",)) -> SearchFilter:
    return SearchFilter(tenant_id=tenant, groups=list(groups))


async def test_vector_search_orders_by_cosine_similarity(sessions: Sessions, tenant: str) -> None:
    await seed(sessions, tenant, [(group(2, "near"), one_hot(0)), (group(3, "far"), one_hot(1))])
    hits = await PostgresVectorIndex(sessions).search(one_hot(0), _filter(tenant), k=2)
    assert [h.row_start for h in hits] == [2, 3]
    assert hits[0].score == pytest.approx(1.0)
    assert hits[1].score == pytest.approx(0.0)


async def test_vector_search_excludes_other_tenant_when_filter_has_tenant(
    sessions: Sessions, tenant: str
) -> None:
    await seed(sessions, tenant, [(group(2, "mine"), one_hot(0))])
    other = f"t-{tenant[2:]}x"
    await PostgresVectorIndex(sessions).search(one_hot(0), _filter(other), k=5)  # no such tenant
    assert await PostgresVectorIndex(sessions).search(one_hot(0), _filter(other), k=5) == []


async def test_vector_search_excludes_old_version_when_not_current(
    sessions: Sessions, tenant: str
) -> None:
    await seed(sessions, tenant, [(group(2, "old"), one_hot(0))])
    await seed(sessions, tenant, [(group(2, "new"), one_hot(0))])  # publishes version 2
    hits = await PostgresVectorIndex(sessions).search(one_hot(0), _filter(tenant), k=5)
    assert [h.text.endswith("new") for h in hits] == [True]


async def test_vector_search_excludes_unpublished_version(sessions: Sessions, tenant: str) -> None:
    await seed(sessions, tenant, [(group(2, "draft"), one_hot(0))], current=False)
    assert await PostgresVectorIndex(sessions).search(one_hot(0), _filter(tenant), k=5) == []


async def test_vector_search_excludes_restricted_chunks_when_user_lacks_group(
    sessions: Sessions, tenant: str
) -> None:
    await seed(sessions, tenant, [(group(2, "salary"), one_hot(0))], groups=["hr"])
    index = PostgresVectorIndex(sessions)
    assert await index.search(one_hot(0), _filter(tenant, ("finance",)), k=5) == []
    assert len(await index.search(one_hot(0), _filter(tenant, ("hr",)), k=5)) == 1


async def test_vector_search_returns_k_rows_when_filter_is_selective(
    sessions: Sessions, tenant: str
) -> None:
    embedder = FakeEmbedder(1024)
    many = [
        (group(n, f"row {n}"), v)
        for n, v in enumerate(embedder.embed([f"t{n}" for n in range(3000)]), 2)
    ]
    await seed(sessions, tenant, many, name="Big.xlsx", groups=["finance"])
    restricted = [
        (group(n, f"hr {n}"), v)
        for n, v in enumerate(embedder.embed([f"h{n}" for n in range(5)]), 2)
    ]
    await seed(sessions, tenant, restricted, name="Hr.xlsx", groups=["hr"])
    hits = await PostgresVectorIndex(sessions).search(
        embedder.embed(["t1"])[0], _filter(tenant, ("hr",)), k=5
    )
    # Limit: at this size the planner picks an exact scan, so this passes with or
    # without relaxed_order (ADR-0004 measured the HNSW case). It guards the result size.
    assert len(hits) == 5
