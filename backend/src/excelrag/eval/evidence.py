from pydantic import BaseModel, ConfigDict


class EvidenceRef(BaseModel):
    """Excel rows (1-based, inclusive) that hold an answer. Never a chunk id."""

    model_config = ConfigDict(frozen=True)

    workbook: str
    sheet: str
    row_start: int
    row_end: int

    def overlaps(self, other: "EvidenceRef") -> bool:
        return (
            self.workbook == other.workbook
            and self.sheet == other.sheet
            and self.row_start <= other.row_end
            and other.row_start <= self.row_end
        )
