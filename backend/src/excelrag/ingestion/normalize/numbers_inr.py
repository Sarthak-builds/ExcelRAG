import re
from decimal import Decimal, InvalidOperation

from excelrag.core.errors import InvalidNumberError
from excelrag.ingestion.cell_value import CellValue

_CURRENCY_PREFIX = re.compile(r"^(?:₹|rs\.?|inr)\s*", re.IGNORECASE)
_PARENTHESES = re.compile(r"^\((?P<inner>.*)\)$")
_DR_CREDIT_SUFFIX = re.compile(r"\s+(?P<side>dr\.?|debit|credit)$", re.IGNORECASE)
_NUMBER_AND_UNIT = re.compile(r"^(?P<number>[\d.,]+)\s*(?P<unit>[^\d\s.,]+)?$")

_LAKH = Decimal(100_000)
_CRORE = Decimal(10_000_000)
# "cr" is always crore. Credit must be written "credit" (decision 2026-12-03).
_UNITS = {
    "lakh": _LAKH,
    "lakhs": _LAKH,
    "lac": _LAKH,
    "lacs": _LAKH,
    "l": _LAKH,
    "लाख": _LAKH,
    "crore": _CRORE,
    "crores": _CRORE,
    "cr": _CRORE,
    "करोड़": _CRORE,
    "करोड": _CRORE,
}


def _split_sign(text: str, dr_positive: bool) -> tuple[str, int]:
    """Remove the sign markers and return the unsigned text with its sign (1 or -1)."""
    body, sign = text.strip(), 1
    if body.startswith("-"):
        body, sign = body[1:].strip(), -1
    body = _CURRENCY_PREFIX.sub("", body)
    if parenthesised := _PARENTHESES.match(body):
        body, sign = parenthesised["inner"].strip(), -1
    if side := _DR_CREDIT_SUFFIX.search(body):
        body = body[: side.start()]
        is_debit = side["side"].lower() != "credit"
        sign *= 1 if is_debit == dr_positive else -1
    return body, sign


def _magnitude(body: str) -> Decimal:
    match = _NUMBER_AND_UNIT.match(body)
    try:
        if match is None:
            return Decimal(body.replace(",", ""))
        number = Decimal(match["number"].replace(",", ""))
        unit = match["unit"]
        return number * _UNITS[unit.lower()] if unit else number
    except (InvalidOperation, KeyError):
        raise InvalidNumberError(f"not a number: {body!r}") from None


def parse_inr(text: str, *, dr_positive: bool = True) -> Decimal:
    """Cell text to Decimal. `dr_positive` sets the sign of Dr; credit gets the opposite."""
    body, sign = _split_sign(text, dr_positive)
    return sign * _magnitude(body)


_NUMBER_IN_TEXT = re.compile(
    r"\d[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|lacs?|crores?|cr|लाख|करोड़|करोड)(?![A-Za-z]))?",
    re.IGNORECASE,
)


def find_numbers(text: str) -> list[Decimal]:
    """Every number in free text, read the Indian way (`1,41,600.00`, `1.416 lakh`)."""
    found: list[Decimal] = []
    for token in _NUMBER_IN_TEXT.findall(text):
        try:
            found.append(parse_inr(token))
        except InvalidNumberError:
            continue
    return found


def group_indian(digits: str) -> str:
    """Group a string of digits the Indian way: 1234567 -> 12,34,567."""
    head, tail = digits[:-3], digits[-3:]
    groups: list[str] = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*groups, tail])


def format_inr(amount: Decimal) -> str:
    """Indian grouping with 2 decimals: 1,23,456.78. The minus sign stays in front."""
    sign = "-" if amount < 0 else ""
    whole, fraction = f"{abs(amount):.2f}".split(".")
    return f"{sign}{group_indian(whole)}.{fraction}"


_LEADING_ZERO_CODE = re.compile(r"^0\d+$")  # "0402" is a code (HSN), not the number 402


def to_decimal(value: CellValue) -> Decimal | None:
    """A cell as an amount, or None when it is not one. Never raises, never guesses."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, str) and not _LEADING_ZERO_CODE.match(value.strip()):
        try:
            return parse_inr(value)
        except InvalidNumberError:
            return None
    return None
