from pydantic import SecretStr

from excelrag.access.rule import SearchFilter
from excelrag.core.config import Settings
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.generation import decline as reasons
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.services.query_wiring import assemble_query_service
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM

EMBEDDER = FakeEmbedder(16)
USER = SearchFilter(tenant_id="acme", groups=["finance"])
ROW_TEXT = "Row 2: SKU: SKU-0001 | Stock: 5"


def _retriever() -> Retriever:
    hit = Hit(chunk_id="c1", workbook_id="w", workbook_name="Stock.xlsx", sheet="Stock",
              row_start=2, row_end=2, text=ROW_TEXT, score=0.0)  # fmt: skip
    entries = [FakeEntry(hit=hit, vector=EMBEDDER.embed([ROW_TEXT])[0], tenant_id="acme",
                         access_groups=["finance"], is_current=True)]  # fmt: skip
    return Retriever(EMBEDDER, FakeVectorIndex(entries), FakeKeywordIndex(entries))


async def _no_tables(user: SearchFilter) -> list[TableInfo]:
    return []


async def test_assembled_service_declines_when_best_source_is_below_the_threshold() -> None:
    # The threshold comes from the settings, so the API and the eval cannot drift apart on it.
    settings = Settings(
        _env_file=None, database_url=SecretStr("postgresql+psycopg://x"), decline_threshold=0.99
    )
    llm = FakeLLM([])  # a code question is routed by rule, and the decline needs no model call
    service = assemble_query_service(settings, _retriever(), llm, llm, _no_tables)

    outcome = await service.answer("SKU-0001 ka stock kitna hai?", USER)

    assert (outcome.result.declined, outcome.result.decline_reason) == (True, reasons.LOW_SCORE)
