import re
from decimal import Decimal, InvalidOperation

from excelrag.core.errors import InvalidNumberError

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


def format_inr(amount: Decimal) -> str:
    """Indian grouping with 2 decimals: 1,23,456.78. The minus sign stays in front."""
    sign = "-" if amount < 0 else ""
    whole, fraction = f"{abs(amount):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups: list[str] = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return sign + ",".join([*groups, tail]) + "." + fraction
