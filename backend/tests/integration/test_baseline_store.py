import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.features.evaluate.eval.baseline_chunks import BaselineChunk
from excelrag.features.evaluate.eval.baseline_store import BaselineVectorIndex, replace_baseline
from tests.integration.seed import one_hot

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]
ANYONE = SearchFilter(tenant_id="nobody", groups=[])


def _chunk(source: str, row: int) -> BaselineChunk:
    return BaselineChunk(
        source=source, sheet="Sales", row_start=row, row_end=row, text=f"row {row}"
    )


async def test_baseline_search_finds_nearest_chunk_and_ignores_the_filter(
    sessions: Sessions,
) -> None:
    await replace_baseline(
        sessions, [_chunk("a.xlsx", 2), _chunk("v2/a.xlsx", 3)], [one_hot(0), one_hot(1)]
    )
    hits = await BaselineVectorIndex(sessions).search(one_hot(1), ANYONE, k=2)
    assert [(h.workbook_id, h.row_start) for h in hits] == [("v2/a.xlsx", 3), ("a.xlsx", 2)]


async def test_replace_baseline_removes_the_old_run(sessions: Sessions) -> None:
    await replace_baseline(sessions, [_chunk("a.xlsx", 2)], [one_hot(0)])
    await replace_baseline(sessions, [_chunk("b.xlsx", 5)], [one_hot(0)])
    hits = await BaselineVectorIndex(sessions).search(one_hot(0), ANYONE, k=5)
    assert [h.workbook_id for h in hits] == ["b.xlsx"]
