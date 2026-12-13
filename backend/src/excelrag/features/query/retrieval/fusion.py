from collections.abc import Sequence

from excelrag.features.query.retrieval.index import Hit


def fuse(lists: Sequence[Sequence[Hit]], k: int = 60, top: int | None = None) -> list[Hit]:
    """Reciprocal Rank Fusion (Slide 10): score = sum of 1 / (k + rank) over the lists.

    Only ranks count, so BM25 and cosine scores need no common scale. A tie keeps the order
    in which the row-group first appeared.
    """
    scores: dict[str, float] = {}
    first_seen: dict[str, Hit] = {}
    for hits in lists:
        for rank, hit in enumerate(hits, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(hit.chunk_id, hit)
    ordered = sorted(scores, key=lambda chunk_id: -scores[chunk_id])  # stable: ties keep order
    fused = [first_seen[c].model_copy(update={"score": scores[c]}) for c in ordered]
    return fused[:top] if top is not None else fused
