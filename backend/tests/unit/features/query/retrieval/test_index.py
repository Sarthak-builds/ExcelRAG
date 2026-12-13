from excelrag.access.rule import SearchFilter
from excelrag.features.query.retrieval.index import FakeEntry, FakeVectorIndex, Hit

FILTER = SearchFilter(tenant_id="acme", groups=["finance"])


def _entry(chunk_id: str, vector: list[float], **changes: object) -> FakeEntry:
    hit = Hit(chunk_id=chunk_id, workbook_id="w", workbook_name="a.xlsx", sheet="S",
              row_start=2, row_end=2, text=chunk_id, score=0.0)  # fmt: skip
    fields: dict[str, object] = {
        "tenant_id": "acme", "access_groups": ["finance"], "is_current": True,
    }  # fmt: skip
    return FakeEntry(hit=hit, vector=vector, **{**fields, **changes})


async def test_fake_vector_index_returns_nearest_first_when_vectors_differ() -> None:
    index = FakeVectorIndex([_entry("far", [0.0, 1.0]), _entry("near", [1.0, 0.0])])
    hits = await index.search([1.0, 0.0], FILTER, k=2)
    assert [h.chunk_id for h in hits] == ["near", "far"]
    assert hits[0].score > hits[1].score


async def test_fake_vector_index_applies_the_filter_when_entry_is_not_allowed() -> None:
    index = FakeVectorIndex(
        [
            _entry("other-tenant", [1.0, 0.0], tenant_id="beta"),
            _entry("old", [1.0, 0.0], is_current=False),
            _entry("restricted", [1.0, 0.0], access_groups=["hr"]),
            _entry("ok", [1.0, 0.0]),
        ]
    )
    assert [h.chunk_id for h in await index.search([1.0, 0.0], FILTER, k=5)] == ["ok"]


async def test_fake_keyword_index_ranks_code_match_first_when_codes_are_given() -> None:
    from excelrag.features.query.retrieval.index import FakeKeywordIndex

    a, b = _entry("a", [1.0]), _entry("b", [1.0])
    a.hit.text, b.hit.text = "buyer sharma", "buyer patel"
    index = FakeKeywordIndex([a, b], codes={"b": "INV/1"})
    hits = await index.search("buyer sharma", ["INV/1"], FILTER, k=5)
    assert [h.chunk_id for h in hits] == ["b", "a"]
