from excelrag.features.evaluate.eval.pipeline import PipelineResult
from excelrag.features.evaluate.eval.runner import QuestionRun
from excelrag.features.evaluate.eval.scoring import score_run
from tests.unit.features.evaluate.eval.builders import make_question, ref


def test_runner_records_per_stage_candidates_when_present() -> None:
    run = QuestionRun(
        question=make_question(needed=[ref(2), ref(9)]),
        result=PipelineResult(stages={"bm25": [ref(2), ref(50)], "final": [ref(2)]}),
    )

    score = score_run(run, k=5)

    assert score.stage_recall == {"bm25": 0.5, "final": 0.5}
    assert score.recall == 0.5  # scored on the "final" stage
    assert score.coverage is False
    assert score.mrr == 1.0


def test_decline_and_no_evidence_questions_are_not_scored_for_retrieval() -> None:
    declined = QuestionRun(
        question=make_question(needed=[ref(2)], behavior="decline"), result=PipelineResult()
    )
    aggregate = QuestionRun(question=make_question(needed=[]), result=PipelineResult())

    assert score_run(declined, k=5).scored is False
    assert score_run(aggregate, k=5).scored is False
