from pydantic import BaseModel

from excelrag.eval.metrics.retrieval import evidence_coverage, mrr, recall_at_k
from excelrag.eval.pipeline import FINAL_STAGE
from excelrag.eval.question import Category
from excelrag.eval.runner import QuestionRun


class QuestionScore(BaseModel):
    id: str
    category: Category
    # Retrieval metrics only exist for questions that have needed evidence and expect an answer.
    # Aggregate and decline questions have none. Access questions that expect a decline are a
    # leak check (Phases 5 and 7), not a recall check.
    scored: bool
    recall: float | None = None
    coverage: bool | None = None
    mrr: float | None = None
    # Stage name -> share of needed evidence that stage returned at all. Shows where it was lost.
    stage_recall: dict[str, float] = {}


def score_run(run: QuestionRun, k: int) -> QuestionScore:
    q = run.question
    if not q.needed_evidence or q.expected_behavior != "answer":
        return QuestionScore(id=q.id, category=q.category, scored=False)
    stages = run.result.stages
    final = stages.get(FINAL_STAGE, [])
    return QuestionScore(
        id=q.id,
        category=q.category,
        scored=True,
        recall=recall_at_k(final, q.needed_evidence, k),
        coverage=evidence_coverage(final, q.needed_evidence, k),
        mrr=mrr(final, q.needed_evidence),
        stage_recall={
            name: recall_at_k(found, q.needed_evidence, max(len(found), 1))
            for name, found in stages.items()
        },
    )
