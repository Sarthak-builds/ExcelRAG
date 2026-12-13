import pytest
from pydantic import ValidationError

from excelrag.features.evaluate.eval.evidence import EvidenceRef


def test_evidence_ref_rejects_row_zero_or_reversed_range() -> None:
    with pytest.raises(ValidationError):
        EvidenceRef(workbook="a.xlsx", sheet="S", row_start=0, row_end=3)
    with pytest.raises(ValidationError):
        EvidenceRef(workbook="a.xlsx", sheet="S", row_start=5, row_end=4)


def test_prompt_refs_keep_only_row_sources_when_the_prompt_also_holds_a_sql_result() -> None:
    from excelrag.features.evaluate.eval.evidence import prompt_refs
    from excelrag.features.query.generation.prompt import PromptSource

    rows = PromptSource(
        label="S1", workbook_id="w1", workbook_name="a.xlsx", sheet="Sales",
        row_start=3, row_end=5, text="t",
    )  # fmt: skip
    sql = PromptSource(label="SQL", kind="sql", workbook_name="", sheet="", text="t")

    refs = prompt_refs([rows, sql], {"w1": "a.xlsx"}.__getitem__)

    assert refs == [EvidenceRef(workbook="a.xlsx", sheet="Sales", row_start=3, row_end=5)]
