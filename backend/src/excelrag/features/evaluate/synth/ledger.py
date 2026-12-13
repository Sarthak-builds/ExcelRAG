import random
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook

from excelrag.features.evaluate.synth.stable_zip import save_stable
from excelrag.formats.dates import fy_period

FILE_NAME = "Ledger_FY24-25.xlsx"
_HEADERS = ("Date", "Voucher No", "Party", "Dr", "Cr")
_PARTIES = (
    "Sharma Traders",
    "Patel Hardware",
    "Verma Electricals",
    "Kulkarni Steel",
    "Gupta Agencies",
    "Mehta Plastics",
)


_EMPLOYEES = (
    ("Ramesh Kulkarni", "Accountant"),
    ("Neha Joshi", "Store Manager"),
    ("Amit Deshmukh", "Sales Executive"),
    ("Priya Nair", "HR Executive"),
    ("Sanjay Rao", "Driver"),
)


@dataclass(frozen=True)
class Salary:
    """A row of the restricted Salaries sheet (access group `hr`)."""

    employee: str
    designation: str
    monthly_salary: Decimal


@dataclass(frozen=True)
class Entry:
    entry_date: date
    voucher_no: str
    party: str
    dr: Decimal | None
    cr: Decimal | None


def build_entries(rng: random.Random, count: int) -> list[Entry]:
    start, end = fy_period(2024)
    entries = []
    for number in range(1, count + 1):
        amount = Decimal(rng.randint(10_000, 2_000_000)) / 100
        is_debit = rng.random() < 0.5
        entries.append(
            Entry(
                entry_date=date.fromordinal(rng.randint(start.toordinal(), end.toordinal())),
                voucher_no=f"V/24-25/{number:04d}",
                party=rng.choice(_PARTIES),
                dr=amount if is_debit else None,
                cr=None if is_debit else amount,
            )
        )
    return entries


def build_salaries(rng: random.Random) -> list[Salary]:
    return [
        Salary(name, role, Decimal(rng.randint(150_000, 900_000)) / 10) for name, role in _EMPLOYEES
    ]


def column_totals(entries: list[Entry]) -> dict[str, Decimal]:
    return {
        "Dr": sum((e.dr or Decimal(0) for e in entries), Decimal(0)),
        "Cr": sum((e.cr or Decimal(0) for e in entries), Decimal(0)),
    }


def write_ledger_workbook(entries: list[Entry], salaries: list[Salary], out_dir: Path) -> str:
    workbook = Workbook()
    sheet = workbook.create_sheet("Ledger")
    del workbook["Sheet"]  # the default empty sheet
    sheet.append(list(_HEADERS))
    for e in entries:
        sheet.append([e.entry_date, e.voucher_no, e.party, e.dr, e.cr])
    restricted = workbook.create_sheet("Salaries")
    restricted.append(["Employee", "Designation", "Monthly Salary"])
    for p in salaries:
        restricted.append([p.employee, p.designation, p.monthly_salary])
    save_stable(workbook, out_dir / FILE_NAME)
    return FILE_NAME
