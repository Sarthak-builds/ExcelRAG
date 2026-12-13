from pathlib import Path

from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.ingest.chunking.workbook import chunk_workbook
from tests.fixtures.tables import workbook_from_rows


def test_chunk_workbook_names_sheet_and_table_in_each_group(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 1]], sheet="Stock")
    (group,) = chunk_workbook(workbook, counter=WhitespaceCounter())
    assert (group.sheet, group.table_id, group.hidden) == ("Stock", "t1", False)


def test_chunk_workbook_skips_hidden_sheet_unless_asked(tmp_path: Path) -> None:
    workbook = workbook_from_rows(tmp_path, ["Item", "Qty"], [["Bolt", 1]])
    workbook.sheets[0].hidden = True
    assert chunk_workbook(workbook, counter=WhitespaceCounter()) == []
    (group,) = chunk_workbook(workbook, counter=WhitespaceCounter(), include_hidden=True)
    assert group.hidden is True
