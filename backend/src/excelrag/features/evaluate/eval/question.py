from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict

from excelrag.features.evaluate.eval.evidence import EvidenceRef

Category = Literal[
    "exact_code_lookup",
    "semantic_lookup",
    "multi_row",
    "aggregate",
    "hybrid",
    "decline",
    "stale_version",
    "access",
    "injection",
]


Lang = Literal["en", "hi", "hinglish"]
Route = Literal["LOOKUP", "AGGREGATE", "HYBRID", "OUT_OF_SCOPE"]
AnswerType = Literal["number", "text", "list", "none"]
Behavior = Literal["answer", "decline"]


class Question(BaseModel):
    """One eval question with its labels. The file format is architecture.md §12.2."""

    model_config = ConfigDict(frozen=True)

    id: str
    question: str
    lang: Lang
    category: Category
    route: Route
    needed_evidence: list[EvidenceRef]
    expected_answer: str | None
    answer_type: AnswerType
    expected_behavior: Behavior
    traps: list[str]
    user_groups: list[str]


def dump_jsonl(questions: Sequence[Question]) -> str:
    """One question per line. UTF-8 text stays readable (Hindi is not escaped)."""
    return "".join(q.model_dump_json() + "\n" for q in questions)
