from collections.abc import Callable, Sequence

from pydantic import BaseModel, ConfigDict, model_validator

from excelrag.features.query.generation.prompt import PromptSource


class EvidenceRef(BaseModel):
    """Excel rows (1-based, inclusive) that hold an answer. Never a chunk id."""

    model_config = ConfigDict(frozen=True)

    workbook: str
    sheet: str
    row_start: int
    row_end: int

    @model_validator(mode="after")
    def _rows_are_one_based_and_ordered(self) -> "EvidenceRef":
        if self.row_start < 1 or self.row_end < self.row_start:
            raise ValueError("rows are 1-based and row_start must not be after row_end")
        return self

    def overlaps(self, other: "EvidenceRef") -> bool:
        return (
            self.workbook == other.workbook
            and self.sheet == other.sheet
            and self.row_start <= other.row_end
            and other.row_start <= self.row_end
        )


def prompt_refs(sources: Sequence[PromptSource], key_of: Callable[[str], str]) -> list[EvidenceRef]:
    """The row-groups a prompt held, as eval evidence. The SQL result is not a sheet, so it is
    left out: the access-leak check is for row-groups."""
    return [
        EvidenceRef(
            workbook=key_of(s.workbook_id), sheet=s.sheet, row_start=s.row_start, row_end=s.row_end
        )
        for s in sources
        if s.kind == "rows"
    ]
