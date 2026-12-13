from excelrag.features.evaluate.eval.judge_items import JudgeItem, to_item
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.result import AnswerResult


def _source(label: str, text: str, kind: str = "rows") -> PromptSource:
    return PromptSource(
        label=label, kind=kind, workbook_name="a.xlsx", sheet="Sales", row_start=2, row_end=3,
        text=text,
    )  # fmt: skip


def test_item_holds_question_answer_and_labelled_source_texts() -> None:
    result = AnswerResult(
        text="Stock is 5 [S1]", declined=False, sources=[_source("S1", "Row 2: Stock: 5")]
    )

    item = to_item("q1", "dev", "How much stock?", result)

    assert item == JudgeItem(
        id="q1", set="dev", question="How much stock?", answer="Stock is 5 [S1]",
        declined=False, sources=["[S1] Row 2: Stock: 5"],
    )  # fmt: skip


def test_item_keeps_the_sql_source_when_the_answer_cites_a_sql_result() -> None:
    result = AnswerResult(
        text="Total 9 [SQL]", declined=False, sources=[_source("SQL", "total: 9", kind="sql")]
    )

    assert to_item("q2", "heldout", "Total?", result).sources == ["[SQL] total: 9"]


def test_item_has_no_sources_when_the_answer_declined_without_any() -> None:
    result = AnswerResult(text="I decline.", declined=True, decline_reason="out_of_scope")

    item = to_item("q3", "dev", "Weather?", result)

    assert (item.declined, item.sources) == (True, [])
