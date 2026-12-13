import re
from dataclasses import dataclass

from pydantic import BaseModel

from excelrag.features.ingest.chunking.render import column_line, row_label, row_parts
from excelrag.features.ingest.chunking.tokens import TokenCounter
from excelrag.features.ingest.ingestion.models import ParsedRow, ParsedTable
from excelrag.formats.columns_i18n import map_column
from excelrag.formats.identifiers import CODE_COLUMNS, find_codes

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_LATIN = re.compile(r"[A-Za-z]")


class ChunkContext(BaseModel):
    workbook_name: str
    sheet: str
    table_id: str = "t1"
    sheet_hidden: bool = False


class RowGroup(BaseModel):
    kind: str = "rows"
    sheet: str
    table_id: str
    row_start: int  # Excel row numbers (1-based): the rows in `text`
    row_end: int
    text: str
    token_count: int
    codes: str  # invoice numbers, GSTINs, PANs and code-column values, space separated
    lang: str  # hi | en | mixed, from the row text
    hidden: bool


@dataclass(frozen=True)
class _Item:
    row: ParsedRow
    parts: list[str]
    tokens: int
    key: str  # the group-by label of this row (carried down from the last filled one)


def _header(table: ParsedTable, context: ChunkContext, first: int, last: int) -> str:
    lines = [
        f"[Workbook: {context.workbook_name} › Sheet: {context.sheet} › Table: {table.name} › "
        f"Rows {first}–{last}]"
    ]
    if table.title:
        lines.append(f"Title: {table.title}")
    lines.append(column_line(table))
    return "\n".join(lines)


def _group_by_index(table: ParsedTable, group_by: str | None) -> int | None:
    if group_by is None:
        return None
    wanted = group_by.casefold()
    for index, name in enumerate(table.header.names):
        if wanted in {name.casefold(), str(map_column(name).canonical)}:
            return index
    return None


def _items(
    table: ParsedTable, counter: TokenCounter, group_by: str | None, include_hidden: bool
) -> list[_Item]:
    index, key, items = _group_by_index(table, group_by), "", []
    for row in table.rows:
        parts = row_parts(table, row, include_hidden)
        if not parts:
            continue
        if index is not None and index < len(row.cells) and row.cells[index].display.strip():
            key = row.cells[index].display.strip()
        line = f"{row_label(row)}: " + " | ".join(parts)
        items.append(_Item(row, parts, counter.count(line), key))
    return items


def _code_values(table: ParsedTable, rows: list[ParsedRow], text: str) -> str:
    code_columns = [
        i for i, name in enumerate(table.header.names) if map_column(name).canonical in CODE_COLUMNS
    ]
    found = [c.value for c in find_codes(text)]
    for row in rows:
        found += [row.cells[i].display for i in code_columns if i < len(row.cells)]
    return " ".join(dict.fromkeys(v.strip() for v in found if v.strip()))


def _lang(body: str) -> str:
    hindi, latin = bool(_DEVANAGARI.search(body)), bool(_LATIN.search(body))
    return "mixed" if hindi and latin else "hi" if hindi else "en"


def _make(
    table: ParsedTable,
    context: ChunkContext,
    counter: TokenCounter,
    rows: list[ParsedRow],
    lines: list[str],
) -> RowGroup:
    first, last = rows[0].row_number, rows[-1].row_number
    body = "\n".join(lines)
    text = _header(table, context, first, last) + "\n" + body
    return RowGroup(
        sheet=context.sheet,
        table_id=context.table_id,
        row_start=first,
        row_end=last,
        text=text,
        token_count=counter.count(text),
        codes=_code_values(table, rows, body),
        lang=_lang(body),
        hidden=context.sheet_hidden,
    )


def _split_row(
    table: ParsedTable,
    context: ChunkContext,
    counter: TokenCounter,
    item: _Item,
    room: int,
) -> list[RowGroup]:
    """A row too long for one group: pack its cells into lines that fit, header repeated."""
    packed: list[list[str]] = [[]]
    used = 0
    for part in item.parts:
        cost = counter.count(part)
        if packed[-1] and used + cost > room:
            packed.append([])
            used = 0
        packed[-1].append(part)
        used += cost
    total = len(packed)
    return [
        _make(
            table,
            context,
            counter,
            [item.row],
            [f"{row_label(item.row, (n, total))}: " + " | ".join(cells)],
        )
        for n, cells in enumerate(packed, start=1)
    ]


def build_row_groups(
    table: ParsedTable,
    context: ChunkContext,
    *,
    counter: TokenCounter,
    budget: int = 400,
    overlap: int = 1,
    group_by: str | None = None,
    include_hidden: bool = False,
) -> list[RowGroup]:
    items = _items(table, counter, group_by, include_hidden)
    if not items:
        return []
    header_cost = counter.count(
        _header(table, context, items[0].row.row_number, items[-1].row.row_number)
    )
    groups: list[RowGroup] = []
    start = 0
    while start < len(items):
        first = items[start]
        if header_cost + first.tokens > budget:
            groups += _split_row(table, context, counter, first, max(budget - header_cost - 4, 1))
            start += 1
            continue
        end, used = start, header_cost + first.tokens
        while end + 1 < len(items):
            nxt = items[end + 1]
            if used + nxt.tokens > budget or nxt.key != first.key:
                break
            end, used = end + 1, used + nxt.tokens
        chosen = items[start : end + 1]
        groups.append(
            _make(
                table,
                context,
                counter,
                [i.row for i in chosen],
                [f"{row_label(i.row)}: " + " | ".join(i.parts) for i in chosen],
            )
        )
        if end == len(items) - 1:
            break  # the last row is covered: another overlap group would only repeat it
        ended_on_boundary = end + 1 < len(items) and items[end + 1].key != first.key
        start = end + 1 if ended_on_boundary else max(start + 1, end + 1 - overlap)
    return groups
