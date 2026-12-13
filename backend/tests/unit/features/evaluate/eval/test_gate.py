from excelrag.features.evaluate.eval.gate import gate
from excelrag.features.evaluate.eval.scoring import QuestionScore


def _score(i: int, recall: float, leak: bool = False) -> QuestionScore:
    return QuestionScore(
        id=f"q{i}", category="exact_code_lookup", scored=True, recall=recall, leak=leak
    )


def _run(recall: float, leak: bool = False) -> list[QuestionScore]:
    return [_score(i, recall, leak and i == 0) for i in range(10)]


def test_gate_passes_when_runs_are_equal() -> None:
    assert gate(_run(0.8), _run(0.8)).passed


def test_gate_fails_when_recall_drops_more_than_four_points() -> None:
    result = gate(_run(0.7), _run(0.8))
    assert not result.passed
    assert "recall fell" in result.reasons[0]


def test_gate_fails_on_any_leak() -> None:
    result = gate(_run(0.8, leak=True), _run(0.8))
    assert not result.passed
    assert "restricted" in result.reasons[0]
