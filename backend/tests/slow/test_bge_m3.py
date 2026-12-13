"""Real-model checks. Slow (2+ GB download on first run), so they are not in `make test`.

Run: `MODEL_CACHE_DIR=D:/hf-cache uv run pytest tests/slow -m slow`
"""

import math
import os
from pathlib import Path

import pytest

from excelrag.embedding.embedder import SentenceTransformerEmbedder
from excelrag.features.ingest.chunking.tokens import HfTokenCounter

pytestmark = pytest.mark.slow
MODEL = "BAAI/bge-m3"


@pytest.fixture(scope="module")
def embedder() -> SentenceTransformerEmbedder:
    cache = os.environ.get("MODEL_CACHE_DIR")
    return SentenceTransformerEmbedder(MODEL, 1024, Path(cache) if cache else None)


def test_real_embedder_gives_unit_vectors_of_1024_dimensions(
    embedder: SentenceTransformerEmbedder,
) -> None:
    (vector,) = embedder.embed(["Invoice INV/24-25/0412 for Sharma Traders"])
    assert len(vector) == 1024
    assert math.isclose(math.sqrt(sum(x * x for x in vector)), 1.0, rel_tol=1e-4)


def test_real_embedder_keeps_batch_order_and_is_stable(
    embedder: SentenceTransformerEmbedder,
) -> None:
    texts = ["cement stock in Indore godown", "जीएसटी चालान संख्या", "salary of employees"]
    batch = embedder.embed(texts)
    single = [embedder.embed([t])[0] for t in texts]
    for left, right in zip(batch, single, strict=True):
        assert sum(a * b for a, b in zip(left, right, strict=True)) > 0.999


def test_real_embedder_puts_hindi_and_english_of_one_meaning_close(
    embedder: SentenceTransformerEmbedder,
) -> None:
    english, hindi, other = embedder.embed(["total sales", "कुल बिक्री", "employee leave policy"])
    close = sum(a * b for a, b in zip(english, hindi, strict=True))
    far = sum(a * b for a, b in zip(english, other, strict=True))
    assert close > far


def test_hf_token_counter_counts_hindi_with_more_tokens_than_words() -> None:
    counter = HfTokenCounter(MODEL)
    text = "कुल बिक्री"
    assert counter.count(text) >= len(text.split())
