import sys

from pydantic import BaseModel

from excelrag.features.evaluate.eval.compare import load_scores
from excelrag.features.evaluate.eval.scoring import QuestionScore

# CI gate (spec 07, 7.7): a run may not get worse than its baseline. A leak always fails.
MAX_DROP = 0.04  # 4 points


class GateResult(BaseModel):
    passed: bool
    reasons: list[str]


def _recall(scores: list[QuestionScore]) -> float:
    values = [s.recall for s in scores if s.scored and s.recall is not None]
    return sum(values) / len(values) if values else 0.0


def _answer_rate(scores: list[QuestionScore]) -> float | None:
    graded = [s for s in scores if s.answer_correct is not None]
    return sum(1 for s in graded if s.answer_correct) / len(graded) if graded else None


def gate(run: list[QuestionScore], baseline: list[QuestionScore]) -> GateResult:
    reasons: list[str] = []
    leaks = [s.id for s in run if s.leak]
    if leaks:
        reasons.append(f"restricted data reached the prompt for: {', '.join(leaks)}")
    if _recall(baseline) - _recall(run) > MAX_DROP:
        reasons.append(f"recall fell from {_recall(baseline):.2f} to {_recall(run):.2f}")
    before, after = _answer_rate(baseline), _answer_rate(run)
    if before is not None and after is not None and before - after > MAX_DROP:
        reasons.append(f"answer match fell from {before:.2f} to {after:.2f}")
    return GateResult(passed=not reasons, reasons=reasons)


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        raise SystemExit(
            "usage: python -m excelrag.features.evaluate.eval.gate <baseline .json> <run .json>"
        )
    result = gate(load_scores(argv[1]), load_scores(argv[0]))
    print("gate: pass" if result.passed else "gate: FAIL\n" + "\n".join(result.reasons))
    raise SystemExit(0 if result.passed else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
