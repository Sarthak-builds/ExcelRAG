from typing import Literal

from pydantic import BaseModel

from excelrag.features.query.generation.result import AnswerResult

# What a judge sees for one answer (Slide 16): the question, the answer and the source texts that
# were in the prompt. Recorded once, so labels and judge scores refer to the same items.


class JudgeItem(BaseModel):
    id: str
    set: Literal["dev", "heldout"]
    question: str
    answer: str
    declined: bool
    sources: list[str]  # "[S1] <text>" or "[SQL] <text>", as the model saw them


def to_item(
    question_id: str, question_set: Literal["dev", "heldout"], question: str, result: AnswerResult
) -> JudgeItem:
    return JudgeItem(
        id=question_id,
        set=question_set,
        question=question,
        answer=result.text,
        declined=result.declined,
        sources=[f"[{s.label}] {s.text}" for s in result.sources],
    )
