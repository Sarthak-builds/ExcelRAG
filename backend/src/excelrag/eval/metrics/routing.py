from collections import Counter
from collections.abc import Sequence


def routing_accuracy(pairs: Sequence[tuple[str, str]]) -> float | None:
    """`pairs` are (expected route, actual route). None when nothing was routed."""
    if not pairs:
        return None
    return sum(1 for expected, actual in pairs if expected == actual) / len(pairs)


def confusion(pairs: Sequence[tuple[str, str]]) -> dict[tuple[str, str], int]:
    return dict(Counter(pairs))
