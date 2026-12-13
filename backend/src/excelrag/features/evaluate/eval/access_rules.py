from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from excelrag.features.evaluate.eval.evidence import EvidenceRef


class WorkbookAccess(BaseModel):
    groups: list[str] = ["finance"]
    sheets: dict[str, list[str]] = {}  # a sheet with its own groups (restricted sheet)


# Access rules of the synthetic corpus (see `synth/ledger.py`: the Salaries sheet is for `hr`).
# The loader writes them into the index; the leak check reads them. One place, two users.
CORPUS_ACCESS: dict[str, WorkbookAccess] = {
    "Ledger_FY24-25.xlsx": WorkbookAccess(groups=["finance", "hr"], sheets={"Salaries": ["hr"]}),
}


def is_restricted(ref: EvidenceRef, groups: Sequence[str]) -> bool:
    """True when a user with `groups` may not read this sheet of the corpus."""
    rule = CORPUS_ACCESS.get(Path(ref.workbook).name, WorkbookAccess())
    allowed = rule.sheets.get(ref.sheet, rule.groups)
    return not set(allowed) & set(groups)
