from pydantic import BaseModel

from excelrag.features.evaluate.eval.access_rules import is_restricted
from excelrag.features.evaluate.eval.metrics.answer import answer_matches
from excelrag.features.evaluate.eval.metrics.retrieval import evidence_coverage, mrr, recall_at_k
from excelrag.features.evaluate.eval.pipeline import FINAL_STAGE
from excelrag.features.evaluate.eval.question import Category
from excelrag.features.evaluate.eval.runner import QuestionRun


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
    # Answer metrics. None when the pipeline gave no answer (stub, retrieval-only ablations).
    declined: bool | None = None
    answer_correct: bool | None = None  # only for questions that expect an answer
    leak: bool | None = None  # a restricted sheet was in the prompt for this user
    expected_decline: bool = False
    route: str | None = None
    expected_route: str | None = None
    sql_ok: bool | None = None
    failure_stage: str | None = None  # set by `evaluate` (eval/failure_stage.py)
    answerable: bool = True  # False: needs SQL (Phase 6), left out of the answer metrics


# These categories need SQL, which comes in Phase 6 (spec 05, decision 9).
_NEEDS_SQL: frozenset[Category] = frozenset({"aggregate", "hybrid"})


def _answer_fields(run: QuestionRun) -> dict[str, object]:
    q, result = run.question, run.result
    if result.answer is None and not result.declined:
        return {}
    fields: dict[str, object] = {
        "declined": result.declined,
        "leak": any(is_restricted(r, q.user_groups) for r in result.prompt_sources),
        "expected_decline": q.expected_behavior == "decline",
        "route": result.route,
        "expected_route": q.route,
        "sql_ok": result.sql_ok,
        "answerable": q.category not in _NEEDS_SQL or result.route is not None,
    }
    if fields["answerable"] and q.expected_behavior == "answer":
        fields["answer_correct"] = not result.declined and answer_matches(
            q.expected_answer, q.answer_type, result.answer or ""
        )
    return fields


def score_run(run: QuestionRun, k: int) -> QuestionScore:
    q = run.question
    extra = _answer_fields(run)
    if not q.needed_evidence or q.expected_behavior != "answer":
        return QuestionScore(id=q.id, category=q.category, scored=False, **extra)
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
        **extra,
    )
