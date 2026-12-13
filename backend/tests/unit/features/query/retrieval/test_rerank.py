import time
from collections.abc import Sequence

from excelrag.features.query.retrieval.index import Hit
from excelrag.features.query.retrieval.rerank import FakeReranker, rerank


def test_fake_reranker_scores_by_token_overlap() -> None:
    reranker = FakeReranker()

    scores = reranker.score(
        "invoice 0412",
        ["Invoice 0412 Sharma Traders", "invoice date", "stock ledger"],
    )

    assert scores == [1.0, 0.5, 0.0]


def _hit(name: str, text: str) -> Hit:
    return Hit(chunk_id=name, workbook_id="w", workbook_name="a.xlsx", sheet="S",
               row_start=2, row_end=2, text=text, score=0.0)  # fmt: skip


async def test_rerank_orders_by_score_and_cuts_to_top_k_when_reranker_works() -> None:
    candidates = [_hit("a", "stock ledger"), _hit("b", "invoice 0412"), _hit("c", "invoice date")]
    result = await rerank(FakeReranker(), "invoice 0412", candidates, top_k=2)
    assert [h.chunk_id for h in result.hits] == ["b", "c"]
    assert result.fallback is False


class _SlowReranker:
    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        time.sleep(0.5)
        return [1.0] * len(texts)


class _BrokenReranker:
    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        raise RuntimeError("model is down")


async def test_rerank_keeps_input_order_and_says_so_when_reranker_is_too_slow() -> None:
    candidates = [_hit("a", "x"), _hit("b", "y"), _hit("c", "z")]
    result = await rerank(_SlowReranker(), "q", candidates, top_k=2, timeout_seconds=0.05)
    assert [h.chunk_id for h in result.hits] == ["a", "b"]
    assert result.fallback is True


async def test_rerank_keeps_input_order_and_says_so_when_reranker_fails() -> None:
    candidates = [_hit("a", "x"), _hit("b", "y")]
    result = await rerank(_BrokenReranker(), "q", candidates, top_k=5)
    assert [h.chunk_id for h in result.hits] == ["a", "b"]
    assert result.fallback is True


async def test_rerank_returns_empty_when_no_candidates() -> None:
    result = await rerank(FakeReranker(), "q", [], top_k=5)
    assert (result.hits, result.fallback) == ([], False)
