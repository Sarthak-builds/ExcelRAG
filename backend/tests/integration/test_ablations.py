from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.evaluate.eval.ablations import Ablation, build_pipeline
from excelrag.features.evaluate.eval.loader import load_corpus
from excelrag.features.evaluate.eval.pipeline import FINAL_STAGE, Pipeline, User
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.query.retrieval.rerank import FakeReranker
from excelrag.features.query.retrieval.retriever import RetrieverConfig

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]
TENANT = "eval-abl"
EMBEDDER = FakeEmbedder(1024)


def _write(path: Path, rows: list[list[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.title = "Sales"
    sheet.append(["Invoice No", "Taxable Value"])
    for row in rows:
        sheet.append(row)
    book.save(path)


@pytest.fixture
async def loaded(sessions: Sessions, tmp_path: Path) -> dict[str, str]:
    _write(tmp_path / "Sales.xlsx", [["INV/24-25/0001", 100], ["INV/24-25/0002", 200]])
    _write(tmp_path / "v2" / "Sales.xlsx", [["INV/24-25/0001", 150], ["INV/24-25/0002", 200]])
    corpus = await load_corpus(
        sessions,
        EMBEDDER,
        WhitespaceCounter(),
        tmp_path,
        tenant_id=TENANT,
        tables_dir=tmp_path / "tables",
    )
    return corpus.keys


def _pipeline(sessions: Sessions, keys: dict[str, str], name: Ablation) -> Pipeline:
    return build_pipeline(
        name, sessions=sessions, embedder=EMBEDDER, reranker=FakeReranker(), keys=keys,
        tenant_id=TENANT, config=RetrieverConfig(final_k=3), codes_boost=3.0,
    )  # fmt: skip


async def _final(sessions: Sessions, keys: dict[str, str], name: Ablation) -> set[str]:
    result = await _pipeline(sessions, keys, name)(
        "INV/24-25/0001 taxable value", User(groups=["finance"])
    )
    return {ref.workbook for ref in result.stages[FINAL_STAGE]}


async def test_a1_returns_only_the_current_version_when_old_version_exists(
    sessions: Sessions, loaded: dict[str, str]
) -> None:
    assert await _final(sessions, loaded, "A1") == {"v2/Sales.xlsx"}


async def test_a0_also_returns_the_old_version_because_it_has_no_filters(
    sessions: Sessions, loaded: dict[str, str]
) -> None:
    assert await _final(sessions, loaded, "A0") == {"Sales.xlsx", "v2/Sales.xlsx"}


@pytest.mark.parametrize(("name", "stages"), [
    ("A0", ["vector", "final"]),
    ("A1", ["vector", "final"]),
    ("A2", ["vector", "bm25", "fused", "final"]),
    ("A3", ["vector", "bm25", "fused", "reranked", "final"]),
])  # fmt: skip
async def test_each_ablation_records_its_stages(
    sessions: Sessions, loaded: dict[str, str], name: Ablation, stages: list[str]
) -> None:
    result = await _pipeline(sessions, loaded, name)("taxable value", User(groups=["finance"]))
    assert list(result.stages) == stages
