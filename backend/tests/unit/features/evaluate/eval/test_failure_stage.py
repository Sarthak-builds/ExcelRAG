import pytest

from excelrag.features.evaluate.eval.failure_stage import tag_failure
from excelrag.features.evaluate.eval.scoring import QuestionScore


def _score(**fields: object) -> QuestionScore:
    base: dict[str, object] = {
        "id": "q1",
        "category": "exact_code_lookup",
        "scored": True,
        "recall": 1.0,
        "coverage": True,
        "mrr": 1.0,
        "stage_recall": {"vector": 1.0, "bm25": 1.0, "fused": 1.0, "final": 1.0},
    }
    return QuestionScore(**{**base, **fields})


def test_no_failure_when_evidence_is_in_the_final_list_and_no_answer_was_asked() -> None:
    assert tag_failure(_score()) is None


@pytest.mark.parametrize(
    ("fields", "stage"),
    [
        (
            {
                "recall": 0.0,
                "coverage": False,
                "stage_recall": {"vector": 0.0, "bm25": 0.0, "fused": 0.0, "final": 0.0},
            },
            "retrieval",
        ),
        (
            {
                "recall": 0.0,
                "coverage": False,
                "stage_recall": {"vector": 1.0, "bm25": 0.0, "fused": 1.0, "final": 0.0},
            },
            "ranking",
        ),
        (
            {
                "route": "LOOKUP",
                "expected_route": "AGGREGATE",
                "declined": False,
                "answer_correct": False,
            },
            "routing",
        ),
        (
            {
                "category": "aggregate",
                "route": "AGGREGATE",
                "expected_route": "AGGREGATE",
                "sql_ok": False,
                "declined": True,
                "answer_correct": False,
            },
            "sql",
        ),
        ({"declined": False, "answer_correct": False}, "generation"),
        ({"declined": True, "answer_correct": False}, "decline"),
    ],
)
def test_failure_stage_is_found_by_rules(fields: dict[str, object], stage: str) -> None:
    assert tag_failure(_score(**fields)) == stage


def test_wrong_decline_is_a_failure_when_a_decline_was_expected() -> None:
    score = _score(
        scored=False, recall=None, coverage=None, mrr=None, declined=False, expected_decline=True
    )
    assert tag_failure(score) == "decline"


def test_right_decline_is_no_failure() -> None:
    score = _score(
        scored=False, recall=None, coverage=None, mrr=None, declined=True, expected_decline=True
    )
    assert tag_failure(score) is None


def test_correct_answer_is_no_failure() -> None:
    assert tag_failure(_score(declined=False, answer_correct=True)) is None
