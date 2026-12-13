from excelrag.features.evaluate.eval.pipeline import PipelineResult
from excelrag.features.evaluate.eval.report import render_markdown
from excelrag.features.evaluate.eval.runner import QuestionRun
from excelrag.features.evaluate.eval.scoring import score_run
from tests.unit.features.evaluate.eval.builders import make_question, ref


def _run(result: PipelineResult, **question: object) -> QuestionRun:
    base = {"needed": [ref(2)], "expected_answer": "2837", "answer_type": "number"}
    return QuestionRun(question=make_question(**{**base, **question}), result=result)  # type: ignore[arg-type]


def test_answer_is_correct_when_it_states_the_expected_number() -> None:
    score = score_run(_run(PipelineResult(answer="Stock is 2,837 [S1]")), k=5)
    assert (score.answer_correct, score.declined) == (True, False)


def test_answer_is_wrong_when_the_system_declines_an_answerable_question() -> None:
    score = score_run(_run(PipelineResult(answer="no", declined=True)), k=5)
    assert (score.answer_correct, score.declined) == (False, True)


def test_leak_is_found_when_prompt_has_a_restricted_sheet_for_the_user() -> None:
    from excelrag.features.evaluate.eval.evidence import EvidenceRef

    secret = EvidenceRef(workbook="Ledger_FY24-25.xlsx", sheet="Salaries", row_start=2, row_end=2)
    leaking = PipelineResult(answer="x", prompt_sources=[secret])
    assert score_run(_run(leaking, groups=["finance"]), k=5).leak is True
    assert score_run(_run(leaking, groups=["hr"]), k=5).leak is False


def test_answer_fields_are_empty_when_the_pipeline_gave_no_answer() -> None:
    score = score_run(_run(PipelineResult()), k=5)
    assert (score.answer_correct, score.declined, score.leak) == (None, None, None)


def test_aggregate_question_has_no_answer_score_because_it_needs_sql() -> None:
    score = score_run(_run(PipelineResult(answer="x"), category="aggregate"), k=5)
    assert score.answer_correct is None


def test_report_shows_answer_metrics_when_answers_exist() -> None:
    scores = [
        score_run(_run(PipelineResult(answer="2837")), k=5),
        score_run(_run(PipelineResult(answer="n", declined=True), behavior="decline",
                       expected_answer=None, answer_type="none", needed=[]), k=5),
    ]  # fmt: skip
    text = render_markdown("A3-answer", __import__("datetime").date(2026, 12, 5), 5, "note", scores)
    assert "## Answer metrics" in text
    assert "answer match" in text
    assert "decline F1" in text
    assert "leaks" in text


def test_aggregate_question_is_scored_when_the_pipeline_used_the_router() -> None:
    result = PipelineResult(answer="Total is 2,837", route="AGGREGATE", sql_ok=True)
    score = score_run(_run(result, category="aggregate"), k=5)
    assert (score.answer_correct, score.route, score.sql_ok) == (True, "AGGREGATE", True)


def test_report_shows_routing_accuracy_and_sql_success_when_routes_exist() -> None:
    scores = [
        score_run(_run(PipelineResult(answer="2837", route="LOOKUP", sql_ok=None)), k=5),
        score_run(
            _run(PipelineResult(answer="x", route="HYBRID", sql_ok=False), category="aggregate"),
            k=5,
        ),
    ]
    text = render_markdown("A4", __import__("datetime").date(2026, 12, 5), 5, "note", scores)
    assert "routing accuracy" in text
    assert "SQL success" in text


def test_report_counts_failures_by_stage() -> None:
    bad = score_run(_run(PipelineResult(answer="x", declined=False), expected_answer="2837"), k=5)
    bad = bad.model_copy(update={"failure_stage": "generation"})
    text = render_markdown("A3", __import__("datetime").date(2026, 12, 5), 5, "note", [bad])
    assert "## Failures by stage" in text
    assert "| generation | 1 |" in text
