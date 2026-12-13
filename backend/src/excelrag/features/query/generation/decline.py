from collections.abc import Sequence

from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.result import AnswerResult

# Reasons we set ourselves (the model gives its own reason when it declines).
NO_SOURCES = "no_sources"  # retrieval found nothing the user may read
VERIFICATION_FAILED = "verification_failed"  # the verifier failed twice
OUT_OF_SCOPE = "out_of_scope"  # the router is sure it is not about the spreadsheets
NO_TABLES = "no_tables"  # the user may query no table
LOW_SCORE = "low_score"  # the best source scored below the threshold τ (config, Phase 7)
MODEL_UNAVAILABLE = "model_unavailable"  # the model failed or its budget is used up
BLOCKED = "blocked"  # a guardrail or a human review stopped the call
NO_MATCHING_ROWS = "no_matching_rows"  # the SQL ran, and no row matched (a NULL total)
SQL_FAILED = "sql_failed"  # the SQL did not pass the guard or did not run, twice

_MESSAGES = {
    NO_SOURCES: "I found nothing in your spreadsheets that answers this question.",
    VERIFICATION_FAILED: "I could not check my answer against the sources, so I do not give it.",
    OUT_OF_SCOPE: "This question is not about your spreadsheets.",
    NO_TABLES: "You have no table I can calculate on.",
    LOW_SCORE: "I am not sure the spreadsheets answer this, so I do not give an answer.",
    MODEL_UNAVAILABLE: "The answer service is down. The rows below are the best matches.",
    BLOCKED: "This question was stopped by a safety check, so I do not give an answer.",
    NO_MATCHING_ROWS: "No rows in your tables match this question, so there is nothing to total.",
    SQL_FAILED: "I could not calculate this from your tables.",
}


def decline(reason: str, sources: Sequence[PromptSource] = ()) -> AnswerResult:
    return AnswerResult(
        text=_MESSAGES.get(reason, reason),
        declined=True,
        decline_reason=reason,
        sources=list(sources),
    )
