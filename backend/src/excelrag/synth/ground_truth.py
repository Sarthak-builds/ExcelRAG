from decimal import Decimal

from pydantic import BaseModel


class GroundTruth(BaseModel):
    """What is true about the written files. Built from the generated data, never from the files."""

    files: list[str]
    # file name -> column header -> sum of that column
    totals: dict[str, dict[str, Decimal]]
