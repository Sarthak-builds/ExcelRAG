import hashlib
import math
from collections.abc import Sequence
from typing import Protocol

Vector = list[float]


class Embedder(Protocol):
    """Turns text into vectors. Local model work, so sync (callers use a thread pool)."""

    def embed(self, texts: Sequence[str]) -> list[Vector]: ...


class FakeEmbedder:
    """Deterministic stand-in for a real model: same text, same unit vector."""

    def __init__(self, dimensions: int = 8) -> None:
        self._dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> list[Vector]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> Vector:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [digest[i % len(digest)] - 127.5 for i in range(self._dimensions)]
        norm = math.sqrt(sum(x * x for x in raw))
        return [x / norm for x in raw]
