from pathlib import Path

from excelrag.features.evaluate.eval.pipeline import User
from excelrag.features.evaluate.eval.query_pipeline import build_query_pipeline
from excelrag.llm.fake import FakeLLM
from tests.unit.features.query.services.test_query_service import _answer, _plan, _service


async def test_pipeline_reports_route_sql_and_sources_for_an_aggregate_question(
    tmp_path: Path,
) -> None:
    llm = FakeLLM(
        [_plan("SELECT SUM(amount) FROM shop__sales"), _answer("Total is 350 [SQL]", "SQL", "350")]
    )
    pipeline = build_query_pipeline(_service(llm, tmp_path), {"w": "Shop.xlsx"}.__getitem__)
    result = await pipeline("What is the total amount?", User(groups=["finance"]))
    assert (result.route, result.sql_ok, result.answer) == ("AGGREGATE", True, "Total is 350 [SQL]")
    assert result.stages == {}  # no search ran for a pure aggregate


async def test_pipeline_keeps_the_search_stages_for_a_lookup_question(tmp_path: Path) -> None:
    llm = FakeLLM([_answer("Amount is 100 [S1]", "S1", "100")])
    pipeline = build_query_pipeline(_service(llm, tmp_path), {"w": "Shop.xlsx"}.__getitem__)
    result = await pipeline("Amount of INV/24-25/0001?", User(groups=["finance"]))
    assert result.route == "LOOKUP"
    assert result.stages["final"][0].workbook == "Shop.xlsx"
    assert [r.row_start for r in result.prompt_sources] == [2]


async def test_pipeline_marks_a_failed_sql_and_declines_for_an_aggregate_question(
    tmp_path: Path,
) -> None:
    llm = FakeLLM([_plan("DROP TABLE x"), _plan("SELECT * FROM missing")])
    pipeline = build_query_pipeline(_service(llm, tmp_path), {"w": "Shop.xlsx"}.__getitem__)
    result = await pipeline("What is the total amount?", User(groups=["finance"]))
    assert (result.declined, result.sql_ok) == (True, False)
