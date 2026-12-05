from collections.abc import Sequence

from excelrag.generation.prompt import PromptSource
from excelrag.generation.result import AnswerResult

# Reasons we set ourselves (the model gives its own reason when it declines).
NO_SOURCES = "no_sources"  # retrieval found nothing the user may read
VERIFICATION_FAILED = "verification_failed"  # the verifier failed twice

_MESSAGES = {
    NO_SOURCES: "I found nothing in your spreadsheets that answers this question.",
    VERIFICATION_FAILED: "I could not check my answer against the sources, so I do not give it.",
}


def decline(reason: str, sources: Sequence[PromptSource] = ()) -> AnswerResult:
    return AnswerResult(
        text=_MESSAGES.get(reason, reason),
        declined=True,
        decline_reason=reason,
        sources=list(sources),
    )
