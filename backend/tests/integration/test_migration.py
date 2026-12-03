import pytest
from alembic import command
from sqlalchemy import create_engine, text

from tests.integration.conftest import _alembic

pytestmark = pytest.mark.integration


def _scalar(url: str, sql: str) -> object:
    with create_engine(url).connect() as connection:
        return connection.execute(text(sql)).scalar()


def _index_def(url: str, name: str) -> str:
    return str(_scalar(url, f"SELECT indexdef FROM pg_indexes WHERE indexname = '{name}'"))


def test_migration_creates_hnsw_index_with_cosine_ops(migrated_url: str) -> None:
    definition = _index_def(migrated_url, "chunks_embedding_hnsw")
    assert "hnsw" in definition
    assert "vector_cosine_ops" in definition
    assert "m='16'" in definition.replace(" ", "") or "m=16" in definition.replace(" ", "")


def test_migration_creates_bm25_index_on_text_and_codes(migrated_url: str) -> None:
    definition = _index_def(migrated_url, "chunks_bm25")
    assert "bm25" in definition
    assert "text" in definition
    assert "codes" in definition


def test_migration_creates_gin_index_on_access_groups(migrated_url: str) -> None:
    assert "gin" in _index_def(migrated_url, "chunks_access_groups_gin")


def test_migration_refuses_two_current_versions_of_one_workbook(migrated_url: str) -> None:
    assert "WHERE is_current" in _index_def(migrated_url, "workbooks_one_current")


def test_migration_downgrades_and_upgrades_again(migrated_url: str) -> None:
    config = _alembic(migrated_url)
    command.downgrade(config, "base")
    assert _scalar(migrated_url, "SELECT to_regclass('public.chunks')") is None
    command.upgrade(config, "head")
    assert _scalar(migrated_url, "SELECT to_regclass('public.chunks')") is not None
