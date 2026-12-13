from collections.abc import Sequence

from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.eval.question import (
    AnswerType,
    Behavior,
    Category,
    Lang,
    Question,
    Route,
)

# Ids are set last, in order, by build_questions.
_NO_ID = ""


def make_question(
    category: Category,
    text: str,
    *,
    lang: Lang = "en",
    route: Route = "LOOKUP",
    evidence: Sequence[EvidenceRef] = (),
    answer: str | None = None,
    answer_type: AnswerType = "text",
    behavior: Behavior = "answer",
    traps: Sequence[str] = (),
    groups: Sequence[str] = ("finance",),
) -> Question:
    return Question(
        id=_NO_ID,
        question=text,
        lang=lang,
        category=category,
        route=route,
        needed_evidence=list(evidence),
        expected_answer=answer,
        answer_type=answer_type,
        expected_behavior=behavior,
        traps=list(traps),
        user_groups=list(groups),
    )
