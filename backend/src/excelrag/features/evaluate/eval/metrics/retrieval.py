from collections.abc import Sequence

from excelrag.features.evaluate.eval.evidence import EvidenceRef


def _found(needed: Sequence[EvidenceRef], returned: Sequence[EvidenceRef]) -> int:
    return sum(1 for n in needed if any(n.overlaps(r) for r in returned))


def recall_at_k(returned: Sequence[EvidenceRef], needed: Sequence[EvidenceRef], k: int) -> float:
    return _found(needed, returned[:k]) / len(needed)


def evidence_coverage(
    returned: Sequence[EvidenceRef], needed: Sequence[EvidenceRef], k: int
) -> bool:
    return _found(needed, returned[:k]) == len(needed)


def mrr(returned: Sequence[EvidenceRef], needed: Sequence[EvidenceRef]) -> float:
    for rank, ref in enumerate(returned, start=1):
        if any(n.overlaps(ref) for n in needed):
            return 1 / rank
    return 0.0
