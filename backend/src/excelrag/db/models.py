import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

EMBEDDING_DIMENSIONS = 1024  # bge-m3. A model change means a new migration (architecture §6.3).


class Base(DeclarativeBase):
    pass


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"))
    email: Mapped[str] = mapped_column(String, unique=True)
    groups: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)


class Workbook(Base):
    __tablename__ = "workbooks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", "version"),
        # At most one current version per name: the database refuses a second one.
        Index(
            "workbooks_one_current",
            "tenant_id",
            "name",
            unique=True,
            postgresql_where=text("is_current"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(String)
    file_sha256: Mapped[str] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String, default="queued")  # queued|processing|ready|failed
    effective_from: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    # Shared sample workbooks: readable from every tenant (access/rule.py, ADR-0012).
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    access_groups: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (Index("chunks_tenant_current", "tenant_id", "is_current"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)  # architecture §5.1 chunk_id
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"))
    workbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workbooks.id", ondelete="CASCADE"))
    workbook_name: Mapped[str] = mapped_column(String)
    version: Mapped[int] = mapped_column(Integer)
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    sheet: Mapped[str] = mapped_column(String)
    table_id: Mapped[str] = mapped_column(String)
    row_start: Mapped[int] = mapped_column(Integer)
    row_end: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String, default="rows")
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    access_groups: Mapped[list[str]] = mapped_column(ARRAY(Text))
    codes: Mapped[str] = mapped_column(Text, default="")
    lang: Mapped[str] = mapped_column(String, default="en")
    token_count: Mapped[int] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(String)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS))


class WorkbookTable(Base):
    """A Parquet snapshot of one table, read by the SQL tool. Same access columns as `chunks`."""

    __tablename__ = "workbook_tables"
    __table_args__ = (UniqueConstraint("workbook_id", "view_name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"))
    workbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workbooks.id", ondelete="CASCADE"))
    workbook_name: Mapped[str] = mapped_column(String)
    version: Mapped[int] = mapped_column(Integer)
    view_name: Mapped[str] = mapped_column(String)
    sheet: Mapped[str] = mapped_column(String)
    table_id: Mapped[str] = mapped_column(String)
    parquet_path: Mapped[str] = mapped_column(Text)
    n_rows: Mapped[int] = mapped_column(Integer)
    columns: Mapped[list[dict[str, str | None]]] = mapped_column(JSONB)
    access_groups: Mapped[list[str]] = mapped_column(ARRAY(Text))
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class IngestJob(Base):
    __tablename__ = "ingest_jobs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    workbook_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workbooks.id", ondelete="CASCADE"))
    state: Mapped[str] = mapped_column(String, default="queued")  # queued|processing|done|failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    payload: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict)  # file path, etc.
