from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.eval.metrics.retrieval import evidence_coverage, mrr, recall_at_k


def ref(sheet: str, start: int, end: int, workbook: str = "gst.xlsx") -> EvidenceRef:
    return EvidenceRef(workbook=workbook, sheet=sheet, row_start=start, row_end=end)


def test_recall_at_k_is_fraction_of_needed_evidence_found() -> None:
    needed = [ref("Sales", 5, 5), ref("Sales", 40, 40)]
    returned = [ref("Sales", 5, 5), ref("Sales", 90, 90)]

    assert recall_at_k(returned, needed, k=2) == 0.5


def test_recall_counts_row_range_overlap_not_exact_match() -> None:
    needed = [ref("Sales", 10, 14)]
    returned = [ref("Sales", 12, 20)]

    assert recall_at_k(returned, needed, k=1) == 1.0


def test_recall_ignores_other_sheet_or_workbook_with_same_rows() -> None:
    needed = [ref("Sales", 10, 14)]
    returned = [ref("Returns", 10, 14), ref("Sales", 10, 14, workbook="other.xlsx")]

    assert recall_at_k(returned, needed, k=2) == 0.0


def test_full_coverage_true_only_when_all_evidence_found() -> None:
    needed = [ref("Sales", 5, 5), ref("Sales", 40, 40)]

    assert evidence_coverage([ref("Sales", 5, 5), ref("Sales", 40, 40)], needed, k=2)
    assert not evidence_coverage([ref("Sales", 5, 5), ref("Sales", 90, 90)], needed, k=2)


def test_mrr_uses_first_relevant_rank() -> None:
    needed = [ref("Sales", 5, 5)]
    returned = [ref("Sales", 90, 90), ref("Sales", 5, 5), ref("Sales", 5, 5)]

    assert mrr(returned, needed) == 0.5


def test_mrr_is_zero_when_nothing_relevant_returned() -> None:
    assert mrr([ref("Sales", 90, 90)], [ref("Sales", 5, 5)]) == 0.0


def test_metrics_reproduce_course_slide_15() -> None:
    """Constructed example with the Slide 15 totals (recall@3 = 0.58, coverage 3 of 6).

    The slide's own six cases are not in the repo. Replace these with them when available.
    """
    filler = [ref("Sales", 900 + i, 900 + i) for i in range(3)]
    cases = [
        ([ref("Sales", 5, 5)], [ref("Sales", 5, 5), *filler]),
        ([ref("Sales", 6, 6), ref("Sales", 7, 7)], [ref("Sales", 6, 6), ref("Sales", 7, 7)]),
        ([ref("Sales", 8, 8)], [*filler[:2], ref("Sales", 8, 8)]),
        ([ref("Sales", 9, 9), ref("Sales", 10, 10)], [ref("Sales", 9, 9), *filler]),
        ([ref("Sales", 11, 11)], filler),
        ([ref("Sales", 12, 12)], [*filler, ref("Sales", 12, 12)]),
    ]

    recalls = [recall_at_k(returned, needed, k=3) for needed, returned in cases]
    covered = [evidence_coverage(returned, needed, k=3) for needed, returned in cases]

    assert round(sum(recalls) / len(recalls), 2) == 0.58
    assert sum(covered) == 3
