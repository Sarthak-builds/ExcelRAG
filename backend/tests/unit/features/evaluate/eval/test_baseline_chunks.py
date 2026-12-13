import itertools
from pathlib import Path

from excelrag.features.evaluate.eval.baseline_chunks import baseline_chunks
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from tests.fixtures.tables import workbook_from_rows

COUNTER = WhitespaceCounter()


def _workbook(path: Path, rows: int = 30):  # type: ignore[no-untyped-def]
    return workbook_from_rows(path, ["Item", "Qty"], [[f"item{n}", n] for n in range(rows)])


def test_chunks_are_cut_at_fixed_size_when_text_is_long(tmp_path: Path) -> None:
    chunks = baseline_chunks(_workbook(tmp_path), "a.xlsx", size=10, counter=COUNTER)
    assert len(chunks) > 3
    assert all(COUNTER.count(c.text) <= 10 for c in chunks)


def test_header_is_written_once_when_table_is_cut_into_chunks(tmp_path: Path) -> None:
    chunks = baseline_chunks(_workbook(tmp_path), "a.xlsx", size=10, counter=COUNTER)
    assert sum("Item Qty" in c.text for c in chunks) == 1


def test_row_range_covers_only_data_rows_when_chunk_has_the_header(tmp_path: Path) -> None:
    first = baseline_chunks(_workbook(tmp_path), "a.xlsx", size=10, counter=COUNTER)[0]
    assert first.row_start == 2  # the header row (1) is not evidence


def test_cut_can_fall_inside_a_row_when_size_does_not_fit_rows(tmp_path: Path) -> None:
    chunks = baseline_chunks(_workbook(tmp_path), "a.xlsx", size=3, counter=COUNTER)
    assert any(c.row_start == c.row_end for c in chunks)
    # a row that is cut in two belongs to both neighbouring chunks
    rows = [(c.row_start, c.row_end) for c in chunks]
    assert any(a[1] == b[0] for a, b in itertools.pairwise(rows))


def test_every_data_row_is_in_some_chunk(tmp_path: Path) -> None:
    chunks = baseline_chunks(_workbook(tmp_path, rows=12), "a.xlsx", size=7, counter=COUNTER)
    covered = {n for c in chunks for n in range(c.row_start, c.row_end + 1)}
    assert covered >= set(range(2, 14))


def test_chunks_name_their_source_and_sheet(tmp_path: Path) -> None:
    (chunk, *_) = baseline_chunks(_workbook(tmp_path), "v2/a.xlsx", size=50, counter=COUNTER)
    assert (chunk.source, chunk.sheet) == ("v2/a.xlsx", "Sales")
