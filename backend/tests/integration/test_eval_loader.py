from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.db.models import Chunk
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.evaluate.eval.loader import load_corpus
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]


def _write(path: Path, rows: list[list[object]], sheets: tuple[str, ...] = ("Sales",)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    first = book.active
    assert first is not None
    first.title = sheets[0]
    for name in sheets[1:]:
        book.create_sheet(name)
    for sheet in book.worksheets:
        sheet.append(["Item", "Qty"])
        for row in rows:
            sheet.append(row)
    book.save(path)


@pytest.fixture
def corpus(tmp_path: Path) -> Path:
    _write(tmp_path / "Stock.xlsx", [["bolt", 1], ["nut", 2]])
    _write(tmp_path / "Ledger_FY24-25.xlsx", [["a", 1]], sheets=("Vouchers", "Salaries"))
    _write(tmp_path / "v2" / "Stock.xlsx", [["bolt", 1], ["nut", 3]])
    return tmp_path


async def _load(sessions: Sessions, corpus: Path) -> dict[str, str]:
    loaded = await load_corpus(
        sessions,
        FakeEmbedder(1024),
        WhitespaceCounter(),
        corpus,
        tenant_id="eval-test",
        tables_dir=corpus / "tables",
    )
    return loaded.keys


async def test_load_corpus_names_every_workbook_by_its_file_path(
    sessions: Sessions, corpus: Path
) -> None:
    keys = await _load(sessions, corpus)
    assert sorted(keys.values()) == ["Ledger_FY24-25.xlsx", "Stock.xlsx", "v2/Stock.xlsx"]


async def test_load_corpus_makes_only_the_v2_file_current_when_names_are_equal(
    sessions: Sessions, corpus: Path
) -> None:
    keys = await _load(sessions, corpus)
    async with sessions() as session:
        rows = await session.execute(
            select(Chunk.workbook_id, Chunk.is_current).where(Chunk.tenant_id == "eval-test")
        )
    current = {keys[str(wb)] for wb, is_current in rows if is_current}
    assert current == {"Ledger_FY24-25.xlsx", "v2/Stock.xlsx"}


async def test_load_corpus_restricts_salaries_sheet_to_hr(sessions: Sessions, corpus: Path) -> None:
    await _load(sessions, corpus)
    async with sessions() as session:
        rows = await session.execute(
            select(Chunk.sheet, Chunk.access_groups).where(
                Chunk.tenant_id == "eval-test", Chunk.workbook_name == "Ledger_FY24-25.xlsx"
            )
        )
    assert {sheet: sorted(groups) for sheet, groups in rows} == {
        "Vouchers": ["finance", "hr"],
        "Salaries": ["hr"],
    }


async def test_load_corpus_twice_gives_the_same_state(sessions: Sessions, corpus: Path) -> None:
    await _load(sessions, corpus)
    await _load(sessions, corpus)
    async with sessions() as session:
        count = await session.scalar(
            text("SELECT count(*) FROM chunks WHERE tenant_id = 'eval-test' AND is_current")
        )
    assert count == 3  # Ledger: 2 sheets, v2 Stock: 1 sheet; one row-group each


async def test_load_corpus_fills_the_baseline_table_for_every_file(
    sessions: Sessions, corpus: Path
) -> None:
    await _load(sessions, corpus)
    async with sessions() as session:
        sources = await session.scalars(text("SELECT DISTINCT source FROM chunks_baseline"))
    assert sorted(sources) == ["Ledger_FY24-25.xlsx", "Stock.xlsx", "v2/Stock.xlsx"]
