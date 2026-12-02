from excelrag.retrieval.rerank import FakeReranker


def test_fake_reranker_scores_by_token_overlap() -> None:
    reranker = FakeReranker()

    scores = reranker.score(
        "invoice 0412",
        ["Invoice 0412 Sharma Traders", "invoice date", "stock ledger"],
    )

    assert scores == [1.0, 0.5, 0.0]
