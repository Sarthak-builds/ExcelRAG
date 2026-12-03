from itertools import product

from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel, ConfigDict

from excelrag.ingestion.cell_value import CellValue


class MergedCell(BaseModel):
    model_config = ConfigDict(frozen=True)

    value: CellValue  # the value of the top-left cell, copied to every covered cell
    origin: tuple[int, int]  # (row, column) of the top-left cell, 1-based
    range: str  # for example "C1:E1"


def expand_merged_cells(sheet: Worksheet) -> dict[tuple[int, int], MergedCell]:
    """Excel keeps the value of a merged range in its top-left cell only. Copy it everywhere."""
    cells: dict[tuple[int, int], MergedCell] = {}
    for merged in sheet.merged_cells.ranges:
        origin = (merged.min_row, merged.min_col)
        value = sheet.cell(*origin).value
        rows = range(merged.min_row, merged.max_row + 1)
        columns = range(merged.min_col, merged.max_col + 1)
        for row, column in product(rows, columns):
            cells[(row, column)] = MergedCell(value=value, origin=origin, range=str(merged))
    return cells
