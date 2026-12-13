import json
from decimal import Decimal

import pytest

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import SqlGenerationError
from excelrag.core.tracing import Tracing
from excelrag.db.snapshot_column import SnapshotColumn
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.retrieval.index import (
    FakeEntry,
    FakeKeywordIndex,
    FakeVectorIndex,
    Hit,
)
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.llm.fake import FakeLLM
from excelrag.mcp_server.tools import ExcelRagTools

EMBED = FakeEmbedder(16)
USER = SearchFilter(tenant_id="acme", groups=["finance"])


def _entry(n: int, text: str, groups: list[str]) -> FakeEntry:
    hit = Hit(chunk_id=f"c{n}", workbook_id="w", workbook_name="Stock.xlsx", sheet="Stock",
              row_start=n, row_end=n, text=text, version=1, score=0.0)  # fmt: skip
    return FakeEntry(hit=hit, vector=EMBED.embed([text])[0], tenant_id="acme",
                     access_groups=groups, is_current=True)  # fmt: skip


def _table(workbook: str = "Stock.xlsx") -> TableInfo:
    return TableInfo(
        view_name="stock__stock", workbook_name=workbook, version=1, sheet="Stock",
        table_id="t1", parquet_path="x.parquet", n_rows=3,
        columns=[SnapshotColumn(name="qty", raw="Qty", canonical=None, dtype="number")],
    )  # fmt: skip


def _tools(entries: list[FakeEntry], llm: FakeLLM, tables: list[TableInfo]) -> ExcelRagTools:
    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        assert user == USER  # the tools always use the caller's own filter
        return tables

    retriever = Retriever(EMBED, FakeVectorIndex(entries), FakeKeywordIndex(entries))
    return ExcelRagTools(lambda: USER, retriever, llm, tables_for, None, Tracing())


async def test_search_rows_returns_only_rows_the_user_may_read() -> None:
    entries = [
        _entry(1, "Row 1: Item: Bolt | Qty: 5", ["finance"]),
        _entry(2, "Row 2: Item: Payroll | Qty: 9", ["hr"]),
    ]
    hits = await _tools(entries, FakeLLM([]), []).search_rows("bolt")
    assert [h.row_start for h in hits] == [1]


async def test_list_workbooks_returns_permitted_tables_only() -> None:
    listing = await _tools([], FakeLLM([]), [_table()]).list_workbooks()
    assert [(w.workbook, w.sheet, w.rows) for w in listing] == [("Stock.xlsx", "Stock", 3)]


async def test_get_schema_returns_columns_when_workbook_is_permitted() -> None:
    text = await _tools([], FakeLLM([]), [_table()]).get_schema("Stock.xlsx")
    assert "qty" in text


async def test_get_schema_says_not_found_when_workbook_is_not_permitted() -> None:
    text = await _tools([], FakeLLM([]), [_table()]).get_schema("Payroll.xlsx")
    assert "no workbook" in text.lower()


async def test_run_sql_rejects_a_write_when_model_returns_one() -> None:
    bad = json.dumps({"sql": "DROP TABLE stock__stock", "tables_used": [], "explanation": "x"})
    tools = _tools([], FakeLLM([bad, bad]), [_table()])
    with pytest.raises(SqlGenerationError):
        await tools.run_sql("drop it")


async def test_run_sql_says_no_tables_when_user_has_none() -> None:
    result = await _tools([], FakeLLM([]), []).run_sql("total qty")
    assert result.rows == []
    assert "no tables" in result.note.lower()


def test_money_type_is_kept_as_text_in_results() -> None:
    from excelrag.mcp_server.tools import jsonable

    assert jsonable(Decimal("10.50")) == "10.50"


async def test_tool_call_fails_when_token_has_expired_since_the_last_call() -> None:
    from excelrag.core.errors import InvalidTokenError

    calls = 0

    def user_for() -> SearchFilter:
        nonlocal calls
        calls += 1
        if calls > 1:
            raise InvalidTokenError("expired")
        return USER

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return [_table()]

    retriever = Retriever(EMBED, FakeVectorIndex([]), FakeKeywordIndex([]))
    tools = ExcelRagTools(user_for, retriever, FakeLLM([]), tables_for, None, Tracing())
    await tools.list_workbooks()
    with pytest.raises(InvalidTokenError):
        await tools.list_workbooks()
