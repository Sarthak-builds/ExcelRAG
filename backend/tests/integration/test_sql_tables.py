from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.chunking.tokens import WhitespaceCounter
from excelrag.eval.loader import load_corpus
from excelrag.indexing.embedder import FakeEmbedder
from excelrag.retrieval.filters import SearchFilter
from excelrag.tools.sql.catalog import permitted_tables
from excelrag.tools.sql.executor import execute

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
    names = {t.view_name for t in await permitted_tables(sessions, _user("finance"))}
    assert "ledger_fy24_25__vouchers" in names
    assert "ledger_fy24_25__salaries" not in names


async def test_hr_user_gets_the_salaries_view_too(sessions: Sessions, loaded: Path) -> None:
    names = {t.view_name for t in await permitted_tables(sessions, _user("finance", "hr"))}
    assert "ledger_fy24_25__salaries" in names


async def test_only_the_current_version_has_a_view(sessions: Sessions, loaded: Path) -> None:
    tables = await permitted_tables(sessions, _user("finance"))
    shop = [t for t in tables if t.view_name == "shop__sales"]
    assert [(t.version, t.n_rows) for t in shop] == [(2, 2)]


async def test_sql_on_loaded_tables_gives_exact_sums_and_a_missing_view_fails(
    sessions: Sessions, loaded: Path
) -> None:
    from excelrag.core.errors import SqlExecutionError

    tables = await permitted_tables(sessions, _user("finance"))
    result = execute("SELECT SUM(amount) FROM ledger_fy24_25__vouchers", tables)
    assert result.rows[0][0] == Decimal("350")
    with pytest.raises(SqlExecutionError):
        execute(
            "SELECT * FROM ledger_fy24_25__salaries", tables
        )  # no view: the user may not read it
