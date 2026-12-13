import re
from collections.abc import Sequence
from decimal import Decimal

from pydantic import BaseModel

from excelrag.core.errors import InvalidNumberError
from excelrag.features.query.generation.answer import Answer
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.formats.numbers_inr import find_numbers, parse_inr

# Deterministic grounding check (architecture §10.2, CLAUDE.md §10): every cited source exists,
# every value the answer states is in a source it cites, and so is every number in the answer
# text. No model is involved.
_CITATION = re.compile(r"\[(?:S\d+|SQL)\]")


class VerifyResult(BaseModel):
    ok: bool
    failures: list[str] = []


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


RESULT_MARK = "\nRESULT\n"


def _evidence(source: PromptSource) -> str:
    """The text a number may come from. For a SQL source only the result rows count: the query
    text and the row ranges hold numbers (`LIMIT 1000`, `rate = 18`) that are not answers."""
    if source.kind == "sql":
        return source.text.split(RESULT_MARK, 1)[-1]
    return source.text


def _claim_failures(answer: Answer, by_label: dict[str, PromptSource]) -> list[str]:
    failures: list[str] = []
    for claim in answer.claims:
        missing = [label for label in claim.sources if label not in by_label]
        if missing or not claim.sources:
            failures.append(f"claim {claim.text!r} cites unknown or no source: {missing or 'none'}")
            continue
        text = "\n".join(_evidence(by_label[label]) for label in claim.sources)
        numbers = set(find_numbers(text))
        failures += [
            f"value {value!r} is not in the cited sources {claim.sources}"
            for value in claim.values
            if not _value_is_in(value, text, numbers)
        ]
    return failures


def _text_failures(answer: Answer, by_label: dict[str, PromptSource]) -> list[str]:
    """Numbers in the answer text must be in some cited source (not only in `claims.values`)."""
    cited = {label for claim in answer.claims for label in claim.sources if label in by_label}
    text = "\n".join(_evidence(by_label[label]) for label in sorted(cited))
    known = set(find_numbers(text))
    shown = _CITATION.sub("", answer.answer)
    return [
        f"the number {number} in the answer is not in the cited sources"
        for number in dict.fromkeys(find_numbers(shown))
        if number not in known
    ]


def verify(answer: Answer, sources: Sequence[PromptSource]) -> VerifyResult:
    if answer.declined:
        return VerifyResult(ok=True)
    if not answer.claims:
        return VerifyResult(ok=False, failures=["the answer has no claims, so nothing is cited"])
    by_label = {s.label: s for s in sources}
    failures = _claim_failures(answer, by_label) + _text_failures(answer, by_label)
    return VerifyResult(ok=not failures, failures=failures)
