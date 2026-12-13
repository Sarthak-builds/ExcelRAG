from decimal import Decimal

from pydantic import BaseModel


class GroundTruth(BaseModel):
    """What is true about the written files. Built from the generated data, never from the files."""

    files: list[str]
    # file name -> column header -> sum of that column
    totals: dict[str, dict[str, Decimal]]
    # Excel row numbers (1-based) that differ between the v1 and v2 workbook.
    v2_changed_rows: list[int]
    # Invoice numbers whose buyer GSTIN fails the checksum on purpose.
    invalid_gstin_invoices: list[str]
