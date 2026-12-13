import pytest

from excelrag.features.query.retrieval.fusion import fuse
from excelrag.features.query.retrieval.index import Hit


def _hit(name: str) -> Hit:
    return Hit(chunk_id=name, workbook_id="w", workbook_name="a.xlsx", sheet="S",
               row_start=2, row_end=2, text=name, score=0.0)  # fmt: skip


def _list(*names: str) -> list[Hit]:
    return [_hit(n) for n in names]


def test_fuse_matches_slide_10_scores_and_order() -> None:
    # A is 1st and 3rd, B is 2nd and 2nd, C is 4th and 1st (k = 60).
    fused = fuse([_list("A", "B", "D", "C"), _list("C", "B", "A", "E")])
    scores = {h.chunk_id: round(h.score, 5) for h in fused}
    assert scores["A"] == 0.03227
    assert scores["B"] == 0.03226
    assert scores["C"] == 0.03202
    assert [h.chunk_id for h in fused[:3]] == ["A", "B", "C"]


def test_fuse_keeps_document_when_only_one_list_has_it() -> None:
    fused = fuse([_list("A"), _list("B")])
    assert {h.chunk_id for h in fused} == {"A", "B"}


def test_fuse_returns_first_list_order_when_other_list_is_empty() -> None:
    assert [h.chunk_id for h in fuse([_list("A", "B", "C"), []])] == ["A", "B", "C"]


def test_fuse_breaks_tie_by_first_appearance() -> None:
    assert [h.chunk_id for h in fuse([_list("A"), _list("B")])] == ["A", "B"]


def test_fuse_cuts_to_top_n_when_asked() -> None:
    assert len(fuse([_list("A", "B", "C")], top=2)) == 2


def test_fuse_uses_k_when_given() -> None:
    fused = fuse([_list("A")], k=10)
    assert fused[0].score == pytest.approx(1 / 11)
