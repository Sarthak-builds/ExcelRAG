import math

from excelrag.indexing.embedder import FakeEmbedder


def test_fake_embedder_is_deterministic_and_unit_length() -> None:
    embedder = FakeEmbedder()

    first, second = embedder.embed(["INV/24-25/0412", "INV/24-25/0412"])

    assert first == second
    assert math.isclose(math.sqrt(sum(x * x for x in first)), 1.0, rel_tol=1e-9)


def test_fake_embedder_returns_different_vectors_when_texts_differ() -> None:
    embedder = FakeEmbedder()

    invoice, ledger = embedder.embed(["INV/24-25/0412", "INV/24-25/0413"])

    assert invoice != ledger
