from excelrag.eval.evidence import EvidenceRef
from excelrag.eval.question import Behavior, Category, Question


def ref(row: int, sheet: str = "S") -> EvidenceRef:
    return EvidenceRef(workbook="a.xlsx", sheet=sheet, row_start=row, row_end=row)


def make_question(
    qid: str = "q1",
    groups: list[str] | None = None,
    needed: list[EvidenceRef] | None = None,
    category: Category = "exact_code_lookup",
    behavior: Behavior = "answer",
) -> Question:
    return Question(
        id=qid,
        question=f"question {qid}",
        lang="en",
        category=category,
        route="LOOKUP",
        needed_evidence=[ref(2)] if needed is None else needed,
        expected_answer="x",
        answer_type="text",
        expected_behavior=behavior,
        traps=[],
        user_groups=groups or ["finance"],
    )
