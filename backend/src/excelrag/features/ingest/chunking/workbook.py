from excelrag.features.ingest.chunking.row_group import ChunkContext, RowGroup, build_row_groups
from excelrag.features.ingest.chunking.tokens import TokenCounter
from excelrag.features.ingest.ingestion.models import ParsedWorkbook


def chunk_workbook(
    workbook: ParsedWorkbook,
    *,
    counter: TokenCounter,
    budget: int = 400,
    overlap: int = 1,
    include_hidden: bool = False,
) -> list[RowGroup]:
    """Row-groups of every table. Hidden sheets are skipped unless `include_hidden` (Q6)."""
    groups: list[RowGroup] = []
    for sheet in workbook.sheets:
        if sheet.hidden and not include_hidden:
            continue
        for number, table in enumerate(sheet.tables, start=1):
            context = ChunkContext(
                workbook_name=workbook.file_name,
                sheet=sheet.name,
                table_id=f"t{number}",
                sheet_hidden=sheet.hidden,
            )
            groups += build_row_groups(
                table,
                context,
                counter=counter,
                budget=budget,
                overlap=overlap,
                include_hidden=include_hidden,
            )
    return groups
