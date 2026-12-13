from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.eval.question import AnswerType, Behavior, Category, Question


def ref(row: int, sheet: str = "S") -> EvidenceRef:
    return EvidenceRef(workbook="a.xlsx", sheet=sheet, row_start=row, row_end=row)


def make_question(
    qid: str = "q1",
    groups: list[str] | None = None,
    needed: list[EvidenceRef] | None = None,
    category: Category = "exact_code_lookup",
    behavior: Behavior = "answer",
    expected_answer: str | None = "x",
    answer_type: AnswerType = "text",
) -> Question:
    return Question(
        id=qid,
        question=f"question {qid}",
        lang="en",
        category=category,
        route="LOOKUP",
        needed_evidence=[ref(2)] if needed is None else needed,
        expected_answer=expected_answer,
        answer_type=answer_type,
        expected_behavior=behavior,
        traps=[],
        user_groups=groups or ["finance"],
    )
