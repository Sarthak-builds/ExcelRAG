import re
from collections.abc import Sequence
from decimal import Decimal

from pydantic import BaseModel

from excelrag.core.errors import InvalidNumberError
from excelrag.generation.answer import Answer
from excelrag.generation.prompt import PromptSource
from excelrag.ingestion.normalize.numbers_inr import parse_inr

# Deterministic grounding check (architecture §10.2, CLAUDE.md §10): every cited source exists
# and every value the answer states is in a source it cites. No model is involved.
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


class VerifyResult(BaseModel):
    ok: bool
    failures: list[str] = []


def _numbers(text: str) -> set[Decimal]:
    found: set[Decimal] = set()
    for token in _NUMBER.findall(text):
        try:
            found.add(parse_inr(token))
        except InvalidNumberError:
            continue
    return found


def _as_number(value: str) -> Decimal | None:
    try:
        return parse_inr(value)
    except InvalidNumberError:
        return None


def _value_is_in(value: str, text: str, numbers: set[Decimal]) -> bool:
    number = _as_number(value)
    if number is not None:
        return number in numbers  # 141600 == 141600.00, and `1.416 lakh` reads as 141600
    return value.strip().casefold() in text.casefold()


def verify(answer: Answer, sources: Sequence[PromptSource]) -> VerifyResult:
    if answer.declined:
        return VerifyResult(ok=True)
    by_label = {s.label: s for s in sources}
    failures: list[str] = []
    for claim in answer.claims:
        missing = [label for label in claim.sources if label not in by_label]
        if missing or not claim.sources:
            failures.append(f"claim {claim.text!r} cites unknown or no source: {missing or 'none'}")
            continue
        text = "\n".join(by_label[label].text for label in claim.sources)
        numbers = _numbers(text)
        failures += [
            f"value {value!r} is not in the cited sources {claim.sources}"
            for value in claim.values
            if not _value_is_in(value, text, numbers)
        ]
    return VerifyResult(ok=not failures, failures=failures)
