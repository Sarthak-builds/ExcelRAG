import json
from decimal import Decimal
from pathlib import Path

import pytest

from excelrag.core.errors import SqlGenerationError
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.context import schema_context
from excelrag.features.query.sql.generate import run_sql_tool
from excelrag.llm.base import LLMResult, Message
from excelrag.llm.fake import FakeLLM
from tests.unit.features.query.sql.test_executor import _tables


def _plan(sql: str) -> str:
    return json.dumps({"sql": sql, "tables_used": ["shop__sales"], "explanation": "sum"})


def _table(tmp_path: Path) -> list[TableInfo]:
    return _tables(tmp_path, [["a", 100], ["b", 250]])


def test_schema_context_lists_view_columns_headers_and_examples(tmp_path: Path) -> None:
    text = schema_context(_table(tmp_path))
    assert 'view="shop__sales"' in text
    assert "amount" in text
    assert '"Amount"' in text
    assert "_row" in text  # the model is told about the row column


def test_schema_context_lists_nothing_when_the_user_may_read_no_table() -> None:
    assert "no tables" in schema_context([]).lower()


async def test_run_sql_tool_returns_the_exact_result_when_the_first_sql_works(
    tmp_path: Path,
) -> None:
    llm = FakeLLM([_plan("SELECT SUM(amount) AS total FROM shop__sales")])
    outcome = await run_sql_tool(llm, "total amount?", _table(tmp_path))
    assert outcome.result.rows[0][0] == Decimal("350")
    assert outcome.repaired is False
    assert outcome.rows_by_view == {"shop__sales": [2, 3]}


async def test_run_sql_tool_repairs_once_when_the_guard_rejects_the_first_sql(
    tmp_path: Path,
) -> None:
    llm = FakeLLM([_plan("DROP TABLE shop__sales"), _plan("SELECT COUNT(*) FROM shop__sales")])
    outcome = await run_sql_tool(llm, "how many?", _table(tmp_path))
    assert outcome.repaired is True
    assert outcome.result.rows[0][0] == 2


async def test_run_sql_tool_tells_the_model_what_failed_when_it_repairs(tmp_path: Path) -> None:
    seen: list[list[Message]] = []

    class Spy(FakeLLM):
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            seen.append(list(messages))
            return await super().complete(messages, schema)

    llm = Spy([_plan("SELECT x FROM nowhere"), _plan("SELECT 1 FROM shop__sales")])
    await run_sql_tool(llm, "q", _table(tmp_path))
    assert "nowhere" in seen[1][-1].content


async def test_run_sql_tool_raises_when_the_repair_also_fails(tmp_path: Path) -> None:
    llm = FakeLLM([_plan("DROP TABLE x"), _plan("SELECT * FROM missing")])
    with pytest.raises(SqlGenerationError):
        await run_sql_tool(llm, "q", _table(tmp_path))


async def test_run_sql_tool_repairs_when_the_reply_is_not_a_plan(tmp_path: Path) -> None:
    llm = FakeLLM(["I cannot", _plan("SELECT COUNT(*) FROM shop__sales")])
    outcome = await run_sql_tool(llm, "q", _table(tmp_path))
    assert outcome.repaired is True


async def test_run_sql_tool_sums_usage_of_both_calls(tmp_path: Path) -> None:
    class Counting(FakeLLM):
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            result = await super().complete(messages, schema)
            return LLMResult(
                text=result.text, usage=result.usage.model_copy(update={"input_tokens": 10})
            )

    llm = Counting([_plan("DROP TABLE x"), _plan("SELECT COUNT(*) FROM shop__sales")])
    outcome = await run_sql_tool(llm, "q", _table(tmp_path))
    assert outcome.usage.input_tokens == 20


async def test_run_sql_tool_names_the_gstin_function_in_the_prompt_when_it_asks_for_sql(
    tmp_path: Path,
) -> None:
    seen: list[str] = []

    class _Log(FakeLLM):
        async def complete(self, messages, schema=None) -> LLMResult:  # type: ignore[no-untyped-def]
            seen.append(messages[0].content)
            return await super().complete(messages, schema)

    llm = _Log([_plan("SELECT COUNT(*) FROM shop__sales")])
    await run_sql_tool(llm, "how many?", _table(tmp_path))
    assert "is_valid_gstin" in seen[0]
