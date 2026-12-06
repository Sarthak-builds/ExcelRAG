from collections.abc import Sequence

from excelrag.generation.prompt import PromptSource
from excelrag.generation.result import AnswerResult

# Reasons we set ourselves (the model gives its own reason when it declines).
NO_SOURCES = "no_sources"  # retrieval found nothing the user may read
VERIFICATION_FAILED = "verification_failed"  # the verifier failed twice
OUT_OF_SCOPE = "out_of_scope"  # the router is sure it is not about the spreadsheets
NO_TABLES = "no_tables"  # the user may query no table
SQL_FAILED = "sql_failed"  # the SQL did not pass the guard or did not run, twice

_MESSAGES = {
    NO_SOURCES: "I found nothing in your spreadsheets that answers this question.",
    VERIFICATION_FAILED: "I could not check my answer against the sources, so I do not give it.",
    OUT_OF_SCOPE: "This question is not about your spreadsheets.",
    NO_TABLES: "You have no table I can calculate on.",
    SQL_FAILED: "I could not calculate this from your tables.",
}


def decline(reason: str, sources: Sequence[PromptSource] = ()) -> AnswerResult:
    return AnswerResult(
        text=_MESSAGES.get(reason, reason),
        declined=True,
        decline_reason=reason,
        sources=list(sources),
    )
