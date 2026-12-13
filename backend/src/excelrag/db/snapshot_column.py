from pydantic import BaseModel

# One column of a stored table snapshot (a Parquet file for the SQL tool, ADR-0002). The ingest
# feature writes it and the query feature reads it, so it lives in a shared package.


class SnapshotColumn(BaseModel):
    name: str  # the name in SQL
    raw: str  # the header as written in the file
    canonical: str | None
    dtype: str  # text | number | date | bool
    examples: list[str] = []  # the most common values (or a few examples), for the model
    min: str | None = None
    max: str | None = None
