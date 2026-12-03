import math
import re
from collections.abc import Sequence
from datetime import date, datetime, timedelta

from pydantic import BaseModel

from excelrag.core.errors import InvalidDateError
from excelrag.ingestion.cell_value import CellValue

# Excel counts days from 30 Dec 1899, because it treats 1900 as a leap year (it was not).
_EXCEL_EPOCH = date(1899, 12, 30)
_FIRST_SAFE_SERIAL = 61  # 1 Mar 1900. Below it, Excel serials include a day that never existed.


def excel_serial_to_date(serial: float) -> date:
    if serial < _FIRST_SAFE_SERIAL:
        raise InvalidDateError(f"Excel serial {serial} is before 1 March 1900")
    return _EXCEL_EPOCH + timedelta(days=math.floor(serial))


_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_NUMERIC = re.compile(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2}|\d{4})$")
_WITH_MONTH_NAME = re.compile(r"^(\d{1,2})[\s\-/]+([A-Za-z]{3,9})[\s\-/,]+(\d{2}|\d{4})$")
_MONTHS = {
    name: number
    for number, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"),
        start=1,
    )
}


def _full_year(digits: str) -> int:
    year = int(digits)
    if len(digits) == 4:
        return year
    return 2000 + year if year < 70 else 1900 + year


def _build(year: int, month: int, day: int, text: str) -> date:
    try:
        return date(year, month, day)
    except ValueError:
        raise InvalidDateError(f"not a real date: {text!r}") from None


def parse_date(text: str, *, day_first: bool = True) -> date:
    body = text.strip()
    if match := _ISO.match(body):
        return _build(int(match[1]), int(match[2]), int(match[3]), text)
    if match := _NUMERIC.match(body):
        first, second = int(match[1]), int(match[2])
        day, month = (first, second) if day_first else (second, first)
        return _build(_full_year(match[3]), month, day, text)
    if match := _WITH_MONTH_NAME.match(body):
        named_month = _MONTHS.get(match[2][:3].lower())
        if named_month is None:
            raise InvalidDateError(f"unknown month name: {text!r}")
        return _build(_full_year(match[3]), named_month, int(match[1]), text)
    raise InvalidDateError(f"not a date: {text!r}")


class DateColumn(BaseModel):
    dates: list[date | None]
    day_first: bool
    # True when the cells cannot tell DD/MM from MM/DD. We chose day-first (Indian default).
    ambiguous: bool


def _decide_order(values: Sequence[CellValue]) -> tuple[bool, bool]:
    """Return (day_first, ambiguous). One cell with 13 in a slot proves the order."""
    day_proof = month_proof = undecided = False
    for value in values:
        if isinstance(value, str) and (match := _NUMERIC.match(value.strip())):
            first, second = int(match[1]), int(match[2])
            if first > 12:
                day_proof = True
            elif second > 12:
                month_proof = True
            elif first != second:
                undecided = True
    if day_proof and month_proof:
        raise InvalidDateError("the column has both DD/MM and MM/DD dates")
    if month_proof:
        return False, False
    return True, undecided and not day_proof


def _parse_cell(value: CellValue, day_first: bool) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, int | float):
        return excel_serial_to_date(value)
    return parse_date(value, day_first=day_first) if value.strip() else None


def parse_date_column(values: Sequence[CellValue]) -> DateColumn:
    day_first, ambiguous = _decide_order(values)
    return DateColumn(
        dates=[_parse_cell(v, day_first) for v in values],
        day_first=day_first,
        ambiguous=ambiguous,
    )


def fy_period(start_year: int) -> tuple[date, date]:
    """Financial year "FY start_year-(start_year+1)": 1 April to 31 March."""
    return date(start_year, 4, 1), date(start_year + 1, 3, 31)


_PERIOD = re.compile(
    r"^(?:Q(?P<quarter>\d)\s*)?FY\s*(?P<first>\d{2}|\d{4})(?:\s*-\s*(?P<second>\d{2}|\d{4}))?$",
    re.IGNORECASE,
)


def _fy_start_year(first: str, second: str | None, text: str) -> int:
    value = int(first)
    if second is None:
        # "FY25" and "FY2025" name the year in which the financial year ends.
        return (value if len(first) == 4 else 2000 + value) - 1
    start = value if len(first) == 4 else 2000 + value
    if int(second) % 100 != (start + 1) % 100:
        raise InvalidDateError(f"financial year must span two consecutive years: {text!r}")
    return start


def _quarter_range(start_year: int, quarter: int) -> tuple[date, date]:
    first_month = 4 + 3 * (quarter - 1)
    year = start_year + (first_month - 1) // 12
    start = date(year, (first_month - 1) % 12 + 1, 1)
    next_start = date(year + (start.month + 2) // 12, (start.month + 2) % 12 + 1, 1)
    return start, next_start - timedelta(days=1)


def parse_period(text: str) -> tuple[date, date]:
    match = _PERIOD.match(text.strip())
    if match is None:
        raise InvalidDateError(f"not a financial period: {text!r}")
    start_year = _fy_start_year(match["first"], match["second"], text)
    if match["quarter"] is None:
        return fy_period(start_year)
    quarter = int(match["quarter"])
    if not 1 <= quarter <= 4:
        raise InvalidDateError(f"quarter must be 1 to 4: {text!r}")
    return _quarter_range(start_year, quarter)
