import json
import sys
from pathlib import Path

from pydantic import BaseModel

from excelrag.core.paths import EVAL_REPORTS_DIR
from excelrag.features.evaluate.eval.failure_stage import tag_failure
from excelrag.features.evaluate.eval.scoring import QuestionScore


class Diff(BaseModel):
    fixed: list[str]  # failed in A, passes in B
    broken: list[str]  # passed in A, fails in B
    still_passing: list[str]
    still_failing: list[str]
    only_in_a: list[str]
    only_in_b: list[str]


def _passes(score: QuestionScore) -> bool:
    return tag_failure(score) is None


def compare(a: list[QuestionScore], b: list[QuestionScore]) -> Diff:
    first = {s.id: s for s in a}
    second = {s.id: s for s in b}
    both = [i for i in first if i in second]
    return Diff(
        fixed=[i for i in both if not _passes(first[i]) and _passes(second[i])],
        broken=[i for i in both if _passes(first[i]) and not _passes(second[i])],
        still_passing=[i for i in both if _passes(first[i]) and _passes(second[i])],
        still_failing=[i for i in both if not _passes(first[i]) and not _passes(second[i])],
        only_in_a=[i for i in first if i not in second],
        only_in_b=[i for i in second if i not in first],
    )


def load_scores(name: str, directory: Path = EVAL_REPORTS_DIR) -> list[QuestionScore]:
    path = Path(name) if Path(name).exists() else directory / name
    return [
        QuestionScore.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))
    ]


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        raise SystemExit(
            "usage: python -m excelrag.features.evaluate.eval.compare "
            "<report A .json> <report B .json>"
        )
    diff = compare(load_scores(argv[0]), load_scores(argv[1]))
    for name, ids in diff.model_dump().items():
        print(f"{name.replace('_', ' ')} ({len(ids)}): {', '.join(ids) or '-'}")


if __name__ == "__main__":
    main(sys.argv[1:])
