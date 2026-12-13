from pydantic import BaseModel

from excelrag.features.ingest.chunking.tokens import TokenCounter
from excelrag.features.ingest.ingestion.models import ParsedTable, ParsedWorkbook

# Ablation A0 (architecture §12.4): the naive way. A table as plain text (like `df.to_string()`),
# cut every `size` tokens, whatever is in the way. No row borders, no repeated header, no
# contextual header. It is the base line that row-groups must beat.


class BaselineChunk(BaseModel):
    source: str  # the file, as the eval labels name it
    sheet: str
    row_start: int  # Excel rows of the data in the chunk (the header row is not evidence)
    row_end: int
    text: str


def _words(table: ParsedTable) -> list[tuple[str, int | None]]:
    """(word, Excel row) for the table text; header words have no row."""
    words: list[tuple[str, int | None]] = [
        (w, None) for name in table.header.names for w in name.split()
    ]
    for row in table.rows:
        cells = [c.display for c in row.cells if c.display.strip()]
        words += [(w, row.row_number) for cell in cells for w in cell.split()]
    return words


def _cut(
    words: list[tuple[str, int | None]], size: int, counter: TokenCounter
) -> list[list[tuple[str, int | None]]]:
    windows: list[list[tuple[str, int | None]]] = [[]]
    used = 0
    for word in words:
        cost = max(counter.count(word[0]), 1)
        if windows[-1] and used + cost > size:
            windows.append([])
            used = 0
        windows[-1].append(word)
        used += cost
    return windows


def baseline_chunks(
    workbook: ParsedWorkbook, source: str, *, size: int = 500, counter: TokenCounter
) -> list[BaselineChunk]:
    chunks: list[BaselineChunk] = []
    for sheet in workbook.sheets:
        for table in sheet.tables:
            for window in _cut(_words(table), size, counter):
                rows = [row for _, row in window if row is not None]
                if not rows:
                    continue  # only header words: no evidence in it
                chunks.append(
                    BaselineChunk(
                        source=source,
                        sheet=sheet.name,
                        row_start=min(rows),
                        row_end=max(rows),
                        text=" ".join(word for word, _ in window),
                    )
                )
    return chunks
