from collections.abc import Sequence
from typing import Protocol


class Reranker(Protocol):
    """Scores each text against the query; higher means more relevant. Sync, like `Embedder`."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]: ...


class FakeReranker:
    """Score = share of query words found in the text, so tests can predict the order."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        query_words = set(query.lower().split())
        return [len(query_words & set(text.lower().split())) / len(query_words) for text in texts]
