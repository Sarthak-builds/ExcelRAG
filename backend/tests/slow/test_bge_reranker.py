"""Real cross-encoder check. Slow (2+ GB download on first run).

Run: `MODEL_CACHE_DIR=D:/hf-cache uv run pytest tests/slow -m slow`
"""

import os
from pathlib import Path

import pytest

from excelrag.features.query.retrieval.rerank import CrossEncoderReranker

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def reranker() -> CrossEncoderReranker:
    cache = os.environ.get("MODEL_CACHE_DIR")
    return CrossEncoderReranker("BAAI/bge-reranker-v2-m3", Path(cache) if cache else None)


def test_real_reranker_scores_the_matching_text_highest(reranker: CrossEncoderReranker) -> None:
    scores = reranker.score(
        "stock of cement in Indore godown",
        ["Item: Cement | Warehouse: Indore | Stock: 120", "Employee: Asha | Salary: 40000"],
    )
    assert scores[0] > scores[1]


def test_real_reranker_keeps_the_order_of_texts(reranker: CrossEncoderReranker) -> None:
    texts = ["invoice INV/24-25/0412", "salary", "invoice INV/24-25/0412 taxable value"]
    scores = reranker.score("taxable value of INV/24-25/0412", texts)
    assert len(scores) == 3
    assert scores[2] > scores[1]
