import hashlib

from pydantic import BaseModel

from excelrag.embedding.embedder import Vector
from excelrag.features.ingest.chunking.row_group import RowGroup


class ChunkRecord(BaseModel):
    """One row of the `chunks` table (architecture §5.1), before it has a version."""

    ordinal: int  # position in the workbook: keeps ids unique when one row splits in parts
    group: RowGroup
    content_hash: str
    embedding: Vector | None = None


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def to_records(groups: list[RowGroup]) -> list[ChunkRecord]:
    return [
        ChunkRecord(ordinal=n, group=group, content_hash=content_hash(group.text))
        for n, group in enumerate(groups)
    ]


def chunk_id(workbook_id: str, version: int, record: ChunkRecord) -> str:
    g = record.group
    where = f"{g.sheet}/{g.table_id}/r{g.row_start}-{g.row_end}"
    return f"{workbook_id}/v{version}/{where}/{record.ordinal}"
