from collections.abc import Sequence

from pydantic import BaseModel

from excelrag.features.evaluate.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.features.evaluate.eval.question import Question


class QuestionRun(BaseModel):
    question: Question
    result: PipelineResult


async def run_eval(pipeline: Pipeline, questions: Sequence[Question]) -> list[QuestionRun]:
    # One by one, in file order: the same input gives the same report.
    return [
        QuestionRun(
            question=q,
            result=await pipeline(q.question, User(groups=q.user_groups)),
        )
        for q in questions
    ]
