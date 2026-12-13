from excelrag.access.rule import SearchFilter
from excelrag.core.tracing import Tracing
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM
from excelrag.mcp_server.server import TOOL_NAMES, build_server
from excelrag.mcp_server.tools import ExcelRagTools


async def _no_tables(user: SearchFilter) -> list[TableInfo]:
    return []


async def test_server_offers_exactly_the_four_read_only_tools() -> None:
    retriever = Retriever(FakeEmbedder(8), FakeVectorIndex([]), FakeKeywordIndex([]))
    tools = ExcelRagTools(
        lambda: SearchFilter(tenant_id="a", groups=[]),
        retriever,
        FakeLLM([]),
        _no_tables,
        None,
        Tracing(),
    )
    listed = await build_server(tools).list_tools()
    assert sorted(t.name for t in listed) == sorted(TOOL_NAMES)
