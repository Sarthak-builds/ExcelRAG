from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

Vector = list[float]


class Embedder(Protocol):
    """Turns text into vectors. Local model work, so sync (callers use a thread pool)."""

    @property
    def dimensions(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[Vector]:
        """Unit-length vectors, in the order of `texts`. Same text, same vector."""
        ...


class FakeEmbedder:
    """Deterministic stand-in for a real model: same text, same unit vector."""

    def __init__(self, dimensions: int = 8) -> None:
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed(self, texts: Sequence[str]) -> list[Vector]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> Vector:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [digest[i % len(digest)] - 127.5 for i in range(self._dimensions)]
        norm = math.sqrt(sum(x * x for x in raw))
        return [x / norm for x in raw]


class SentenceTransformerEmbedder:
    """bge-m3 (or any sentence-transformers model). The model loads on first use (2+ GB)."""

    def __init__(
        self, model_name: str, dimensions: int, cache_dir: Path | None = None, batch_size: int = 16
    ) -> None:
        self._model_name = model_name
        self._dimensions = dimensions
        self._cache_dir = cache_dir
        self._batch_size = batch_size
        self._model: SentenceTransformer | None = None

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _load(self) -> SentenceTransformer:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(
                self._model_name,
                cache_folder=str(self._cache_dir) if self._cache_dir else None,
            )
        return self._model

    def embed(self, texts: Sequence[str]) -> list[Vector]:
        # bge-m3 needs no query/passage prefix. normalize_embeddings makes cosine = dot product.
        matrix = self._load().encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return [[float(x) for x in row] for row in matrix]
