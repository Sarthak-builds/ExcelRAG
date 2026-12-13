from typing import Literal

from excelrag.features.evaluate.eval.scoring import QuestionScore

FailureStage = Literal["retrieval", "ranking", "routing", "sql", "generation", "decline"]

# Stages that return candidates before the final cut. If none of them has the evidence, the
# search lost it (retrieval). If one has it and the final list does not, the order did (ranking).
_CANDIDATE_STAGES = ("vector", "bm25", "fused", "reranked")


def _decline_failure(score: QuestionScore) -> bool:
    return bool(score.declined) != score.expected_decline


def tag_failure(score: QuestionScore) -> FailureStage | None:
    """Where the question went wrong, by rules (no model). None when it did not go wrong.

    Order matters: the earliest broken stage is the cause, later ones are consequences."""
    if (
        score.route is not None
        and score.expected_route is not None
        and score.route != score.expected_route
    ):
        return "routing"
    if score.sql_ok is False:
        return "sql"
    if score.scored and (score.recall or 0.0) < 1.0:
        found = [v for k, v in score.stage_recall.items() if k in _CANDIDATE_STAGES]
        return "ranking" if any(v >= 1.0 for v in found) else "retrieval"
    if score.declined is None:
        return None  # a retrieval-only run: nothing about answers to judge
    if _decline_failure(score):
        return "decline"
    if score.answer_correct is False:
        return "generation"
    return None
