from collections.abc import Sequence

from excelrag.llm.base import Message

_CHARS_PER_TOKEN = 4  # a rough rule for English and Latin-script Hindi; only used for limits


def estimate_tokens(messages: Sequence[Message]) -> int:
    """A cheap size estimate. Exact counts come back in `Usage` after the call."""
    return sum(len(m.content) for m in messages) // _CHARS_PER_TOKEN + 1
