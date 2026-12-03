import pytest
from pydantic import ValidationError

from excelrag.eval.evidence import EvidenceRef


def test_evidence_ref_rejects_row_zero_or_reversed_range() -> None:
    with pytest.raises(ValidationError):
        EvidenceRef(workbook="a.xlsx", sheet="S", row_start=0, row_end=3)
    with pytest.raises(ValidationError):
        EvidenceRef(workbook="a.xlsx", sheet="S", row_start=5, row_end=4)
