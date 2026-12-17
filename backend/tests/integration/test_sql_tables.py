from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import (
    FILTER_CLAUSE,
    SearchFilter,
    allows,
    filter_params,
    workbook_visible,
)
from excelrag.db.models import WorkbookTable
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.evaluate.eval.loader import load_corpus
from excelrag.features.ingest.chunking.tokens import WhitespaceCounter
from excelrag.features.query.sql.catalog import permitted_tables
from excelrag.features.query.sql.executor import execute

pytestmark = pytest.mark.integration
Sessions = async_sessionmaker[AsyncSession]
TENANT = "eval-sql"


def _write(path: Path, sheets: dict[str, list[list[object]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    first = book.active
    assert first is not None
    for number, (name, rows) in enumerate(sheets.items()):
        sheet = first if number == 0 else book.create_sheet()
        sheet.title = name
        sheet.append(["Item", "Amount"])
        for row in rows:
            sheet.append(row)
    book.save(path)


@pytest.fixture
async def loaded(sessions: Sessions, tmp_path: Path) -> Path:
    _write(tmp_path / "Ledger_FY24-25.xlsx", {"Vouchers": [["a", 100], ["b", 250]],
                                              "Salaries": [["ramesh", 54341.70]]})  # fmt: skip
    _write(tmp_path / "Shop.xlsx", {"Sales": [["old", 1]]})
    _write(tmp_path / "v2" / "Shop.xlsx", {"Sales": [["new", 2], ["new2", 3]]})
    await load_corpus(sessions, FakeEmbedder(1024), WhitespaceCounter(), tmp_path,
                      tenant_id=TENANT, tables_dir=tmp_path / "tables")  # fmt: skip
    return tmp_path


def _user(*groups: str) -> SearchFilter:
    return SearchFilter(tenant_id=TENANT, groups=list(groups))


async def test_finance_user_gets_no_view_for_the_hr_only_sheet(
    sessions: Sessions, loaded: Path
) -> None:
    names = {
        t.view_name for t in await permitted_tables(sessions, _user("finance"), loaded / "tables")
    }
    assert "ledger_fy24_25__vouchers" in names
    assert "ledger_fy24_25__salaries" not in names


async def test_hr_user_gets_the_salaries_view_too(sessions: Sessions, loaded: Path) -> None:
    names = {
        t.view_name
        for t in await permitted_tables(sessions, _user("finance", "hr"), loaded / "tables")
    }
    assert "ledger_fy24_25__salaries" in names


async def test_only_the_current_version_has_a_view(sessions: Sessions, loaded: Path) -> None:
    tables = await permitted_tables(sessions, _user("finance"), loaded / "tables")
    shop = [t for t in tables if t.view_name == "shop__sales"]
    assert [(t.version, t.n_rows) for t in shop] == [(2, 2)]


async def test_sql_on_loaded_tables_gives_exact_sums_and_a_missing_view_fails(
    sessions: Sessions, loaded: Path
) -> None:
    from excelrag.core.errors import SqlExecutionError

    tables = await permitted_tables(sessions, _user("finance"), loaded / "tables")
    result = execute("SELECT SUM(amount) FROM ledger_fy24_25__vouchers", tables)
    assert result.rows[0][0] == Decimal("350")
    with pytest.raises(SqlExecutionError):
        execute(
            "SELECT * FROM ledger_fy24_25__salaries", tables
        )  # no view: the user may not read it


async def test_the_three_forms_of_the_access_rule_return_the_same_rows(
    sessions: Sessions, loaded: Path
) -> None:
    users = [
        _user("finance"),
        _user("hr"),
        _user("finance", "hr"),
        _user(),
        SearchFilter(tenant_id="another-tenant", groups=["finance", "hr"]),
    ]
    seen: list[int] = []
    async with sessions() as session:
        stored = list(await session.scalars(select(WorkbookTable)))
        for user in users:
            raw_sql = text(f"SELECT id FROM workbook_tables WHERE {FILTER_CLAUSE}")
            raw = {r.id for r in await session.execute(raw_sql, filter_params(user))}
            orm = set(
                await session.scalars(
                    select(WorkbookTable.id).where(
                        workbook_visible(WorkbookTable, user, current_only=True)
                    )
                )
            )
            python = {
                t.id
                for t in stored
                if allows(
                    user,
                    tenant_id=t.tenant_id,
                    access_groups=t.access_groups,
                    is_current=t.is_current,
                    workbook_id=str(t.workbook_id),
                )
            }
            assert raw == orm == python, user
            seen.append(len(raw))
    # Not trivial: the rule lets some rows through (finance, finance + hr) and keeps others out.
    finance, hr, both, nobody, other_tenant = seen
    assert 0 < finance < both
    assert 0 < hr < both
    assert nobody == other_tenant == 0


async def test_sql_runs_when_the_stored_path_came_from_another_machine(
    sessions: Sessions, loaded: Path
) -> None:
    # A host run stored `C:\\...`; the API in Docker reads the same row with its own tables folder.
    async with sessions() as session:
        await session.execute(
            text(
                "UPDATE workbook_tables SET parquet_path = 'C:\\Workspace\\x\\data\\tables\\'"
                " || split_part(replace(parquet_path, '\\', '/'), '/', -2) || '\\'"
                " || split_part(replace(parquet_path, '\\', '/'), '/', -1) WHERE tenant_id = :t"
            ),
            {"t": TENANT},
        )
        await session.commit()
    tables = await permitted_tables(sessions, _user("finance"), loaded / "tables")
    result = execute("SELECT SUM(amount) FROM ledger_fy24_25__vouchers", tables)
    assert result.rows[0][0] == Decimal("350")
