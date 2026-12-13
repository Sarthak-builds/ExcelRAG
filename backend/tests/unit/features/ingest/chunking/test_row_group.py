import re
from itertools import pairwise
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from excelrag.features.ingest.chunking.row_group import ChunkContext, build_row_groups
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.ingest.ingestion.models import ParsedCell, ParsedRow, ParsedTable
from tests.fixtures.tables import table_from_rows

CONTEXT = ChunkContext(workbook_name="Sales.xlsx", sheet="Sales")
COUNTER = WhitespaceCounter()
_ROW_LINE = re.compile(r"^Row (\d+)", re.MULTILINE)


def _table(path: Path, n_rows: int, width: int = 3) -> ParsedTable:
    header = [f"Col{c}" for c in range(width)]
    return table_from_rows(
        path, header, [[f"v{r}x{c}" for c in range(width)] for r in range(n_rows)]
    )


def _with_rows(base: ParsedTable, rows: list[list[str]]) -> ParsedTable:
    parsed = [
        ParsedRow(
            row_number=i + 2, is_total_row=False, cells=[ParsedCell(display=v, value=v) for v in r]
        )
        for i, r in enumerate(rows)
    ]
    return base.model_copy(update={"rows": parsed})


def _rows_in(text: str) -> list[int]:
    return [int(n) for n in _ROW_LINE.findall(text)]


def test_every_group_starts_with_context_header(tmp_path: Path) -> None:
    groups = build_row_groups(_table(tmp_path, 20), CONTEXT, budget=40, counter=COUNTER)
    assert len(groups) > 1
    for group in groups:
        assert group.text.startswith("[Workbook: Sales.xlsx › Sheet: Sales › ")
        assert "Columns: Col0 | Col1 | Col2" in group.text


def test_groups_overlap_by_one_row(tmp_path: Path) -> None:
    groups = build_row_groups(_table(tmp_path, 20), CONTEXT, budget=40, overlap=1, counter=COUNTER)
    for first, second in pairwise(groups):
        assert second.row_start == first.row_end


def test_groups_do_not_overlap_when_overlap_is_zero(tmp_path: Path) -> None:
    groups = build_row_groups(_table(tmp_path, 20), CONTEXT, budget=40, overlap=0, counter=COUNTER)
    for first, second in pairwise(groups):
        assert second.row_start == first.row_end + 1


def test_overlong_row_splits_by_columns_with_header_repeated(tmp_path: Path) -> None:
    table = _table(tmp_path, 1, width=30)
    groups = build_row_groups(table, CONTEXT, budget=60, counter=COUNTER)
    assert len(groups) > 1
    assert {(g.row_start, g.row_end) for g in groups} == {(2, 2)}
    assert all("(part " in g.text and g.text.startswith("[Workbook") for g in groups)


def test_group_by_boundary_starts_new_group_when_label_changes(tmp_path: Path) -> None:
    rows = [["A", "x"], ["A", "y"], ["B", "z"], ["B", "w"]]
    table = table_from_rows(tmp_path, ["Supplier", "Item"], rows)
    groups = build_row_groups(table, CONTEXT, budget=400, group_by="Supplier", counter=COUNTER)
    assert [(g.row_start, g.row_end) for g in groups] == [(2, 3), (4, 5)]


def test_codes_are_collected_from_group_text(tmp_path: Path) -> None:
    table = table_from_rows(tmp_path, ["Invoice No", "Amount"], [["INV/24-25/0412", 5]])
    (group,) = build_row_groups(table, CONTEXT, counter=COUNTER)
    assert "INV/24-25/0412" in group.codes.split()


@pytest.fixture(scope="module")
def base_table(tmp_path_factory: pytest.TempPathFactory) -> ParsedTable:
    return _table(tmp_path_factory.mktemp("base"), 1)


@settings(max_examples=60, deadline=None)
@given(
    rows=st.lists(
        st.lists(st.text("abc xyz", min_size=1, max_size=40), min_size=3, max_size=3),
        min_size=1,
        max_size=40,
    ),
    budget=st.integers(min_value=200, max_value=300),
    overlap=st.integers(min_value=0, max_value=2),
)
def test_row_group_invariants_hold_for_any_table(
    base_table: ParsedTable, rows: list[list[str]], budget: int, overlap: int
) -> None:
    table = _with_rows(base_table, rows)
    groups = build_row_groups(table, CONTEXT, budget=budget, overlap=overlap, counter=COUNTER)
    covered = {n for g in groups for n in _rows_in(g.text)}
    # A row with no content (every cell blank) renders to nothing, so it is in no group.
    with_content = {r.row_number for r in table.rows if any(c.display.strip() for c in r.cells)}
    assert covered == with_content  # every row that holds something is in a group
    for group in groups:
        assert group.text.startswith("[Workbook:")
        seen = _rows_in(group.text)
        assert (min(seen), max(seen)) == (group.row_start, group.row_end)  # cited range = text
        assert group.token_count == COUNTER.count(group.text)
        if group.row_start != group.row_end:
            assert group.token_count <= budget


def test_blank_row_is_in_no_group_when_every_cell_is_blank(base_table: ParsedTable) -> None:
    table = _with_rows(base_table, [["abc", "xyz", "abc"], [" ", " ", " "], ["xyz", "abc", "xyz"]])
    groups = build_row_groups(table, CONTEXT, budget=300, overlap=0, counter=COUNTER)
    assert {n for g in groups for n in _rows_in(g.text)} == {2, 4}
