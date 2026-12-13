from excelrag.features.evaluate.eval.compare import compare
from excelrag.features.evaluate.eval.scoring import QuestionScore


def _s(qid: str, recall: float) -> QuestionScore:
    stage = {"fused": recall, "final": recall}
    return QuestionScore(id=qid, category="exact_code_lookup", scored=True, recall=recall,
                         coverage=recall == 1.0, mrr=recall, stage_recall=stage)  # fmt: skip


def test_compare_lists_fixed_broken_and_unchanged_questions() -> None:
    before = [_s("q1", 0.0), _s("q2", 1.0), _s("q3", 1.0), _s("q4", 0.0)]
    after = [_s("q1", 1.0), _s("q2", 0.0), _s("q3", 1.0), _s("q4", 0.0)]
    diff = compare(before, after)
    assert diff.fixed == ["q1"]
    assert diff.broken == ["q2"]
    assert diff.still_passing == ["q3"]
    assert diff.still_failing == ["q4"]


def test_compare_ignores_questions_that_are_in_only_one_run() -> None:
    diff = compare([_s("q1", 1.0)], [_s("q1", 1.0), _s("q2", 0.0)])
    assert diff.only_in_b == ["q2"]
    assert diff.still_failing == []
