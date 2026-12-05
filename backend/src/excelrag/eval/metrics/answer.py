import re
from collections.abc import Sequence
from decimal import Decimal

from pydantic import BaseModel

from excelrag.core.errors import InvalidNumberError
from excelrag.ingestion.normalize.numbers_inr import parse_inr

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TOLERANCE = Decimal("0.01")  # one paisa (architecture §12.3)


def _numbers(text: str) -> list[Decimal]:
    found: list[Decimal] = []
    for token in _NUMBER.findall(text):
        try:
            found.append(parse_inr(token))
        except InvalidNumberError:
            continue
    return found


def _item_in(item: str, answer: str) -> bool:
    try:
        wanted = parse_inr(item)
    except InvalidNumberError:
        return item.strip().casefold() in answer.casefold()
    return any(abs(n - wanted) <= _TOLERANCE for n in _numbers(answer))


def answer_matches(expected: str | None, answer_type: str, answer: str) -> bool:
    """Does the answer text state the expected value? Number: within a paisa. Text: contained,
    without case. List: every `;`-separated item. An LLM judge replaces this in Phase 7."""
    if expected is None or answer_type == "none":
        return False
    if answer_type == "number":
        return _item_in(expected, answer)
    if answer_type == "list":
        return all(_item_in(item, answer) for item in expected.split(";") if item.strip())
    return expected.strip().casefold() in answer.casefold()


class DeclineScores(BaseModel):
    precision: float | None  # of the declines, how many were right
    recall: float | None  # of the questions that needed a decline, how many got one
    f1: float | None


def decline_scores(pairs: Sequence[tuple[bool, bool]]) -> DeclineScores:
    """`pairs` are (expected decline, declined)."""
    true_positive = sum(1 for expected, declined in pairs if expected and declined)
    declined = sum(1 for _, did in pairs if did)
    expected = sum(1 for want, _ in pairs if want)
    precision = true_positive / declined if declined else None
    recall = true_positive / expected if expected else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    return DeclineScores(precision=precision, recall=recall, f1=f1)
