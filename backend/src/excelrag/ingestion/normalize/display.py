import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel

from excelrag.ingestion.cell_value import CellValue
from excelrag.ingestion.normalize.numbers_inr import group_indian

# The text a person sees in a cell, built from the stored value and its number format.
# We cover the common formats. For any other format we give `str(value)` and say so:
# `approximated=True` becomes the flag `display_approximated` in the pipeline.
#
# Assumption (this tool serves India): a grouping format such as `#,##0` shows Indian grouping
# (12,34,567). Excel shows the grouping of the viewer's region, and the file does not store it.

_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_ESCAPED = r"\\."  # a backslash and the one character after it
_LITERAL_TEXT = re.compile(rf'"[^"]*"|{_ESCAPED}|\[[^\]]*\]')  # quoted, escaped, [bracketed]
_NUMBER_TOKEN = re.compile(rf'"[^"]*"|{_ESCAPED}|\[[^\]]*\]|_.|\*.|[#0?,.%]+|.', re.DOTALL)
_DATE_TOKEN = re.compile(
    rf'"[^"]*"|{_ESCAPED}|\[[^\]]*\]|yyyy|yy|mmmm|mmm|mm|m|dddd|ddd|dd|d|.',
    re.IGNORECASE | re.DOTALL,
)
_NUMERIC_RUN = re.compile(r"^[#0?,.%]+$")
_CURRENCY_BRACKET = re.compile(r"^\[\$([^\]-]*)[^\]]*\]$")


class DisplayValue(BaseModel):
    text: str
    approximated: bool = False


@dataclass(frozen=True)
class _Pattern:
    prefix: str
    run: str  # digit placeholders, for example "#,##0.00"
    suffix: str
    percent: bool


def _literal(token: str) -> str:
    """The text a format token prints, when it is not a digit placeholder."""
    if currency := _CURRENCY_BRACKET.match(token):
        return currency[1]
    if token.startswith(("[", "_", "*")):
        return ""  # colour, condition, spacing, repeat fill
    if token.startswith('"'):
        return token[1:-1]
    return token[1] if token.startswith("\\") else token


def _parse_pattern(section: str) -> _Pattern | None:
    """None when the section has more than one run of placeholders, or fractions (`?`)."""
    prefix, suffix, run, percent = "", "", None, False
    for token in _NUMBER_TOKEN.findall(section):
        if not _NUMERIC_RUN.match(token):
            if run is None:
                prefix += _literal(token)
            else:
                suffix += _literal(token)
            continue
        if run is not None or "?" in token:
            return None
        percent, run = "%" in token, token.replace("%", "")
    return None if run is None else _Pattern(prefix, run, suffix, percent)


def _render_digits(amount: Decimal, run: str, percent: bool) -> str:
    whole_mask, _, fraction_mask = run.partition(".")
    amount = amount * 100 if percent else amount
    quantum = Decimal(1).scaleb(-len(fraction_mask))
    whole, _, fraction = f"{amount.quantize(quantum, ROUND_HALF_UP):f}".partition(".")
    whole = whole.zfill(whole_mask.replace(",", "").count("0"))
    required = fraction_mask.count("0")
    while len(fraction) > required:
        if not fraction.endswith("0"):
            break
        fraction = fraction[:-1]
    grouped = group_indian(whole) if "," in whole_mask else whole
    return grouped + ("." + fraction if fraction else "")


def _display_number(value: float, fmt: str) -> DisplayValue:
    sections = fmt.split(";")
    if sections[0].lstrip().startswith("[>") or sections[0].lstrip().startswith("[<"):
        sections = sections[-1:]  # conditional sections: the last one is the general case
    negative = value < 0
    section = sections[1] if negative and len(sections) > 1 else sections[0]
    pattern = _parse_pattern(section)
    if pattern is None:
        return DisplayValue(text=str(value), approximated=True)
    digits = _render_digits(abs(Decimal(str(value))), pattern.run, pattern.percent)
    text = pattern.prefix + digits + ("%" if pattern.percent else "") + pattern.suffix
    own_sign_section = negative and len(sections) > 1
    return DisplayValue(text="-" + text if negative and not own_sign_section else text)


def _is_date_format(fmt: str) -> bool:
    cleaned = _LITERAL_TEXT.sub("", fmt).lower()
    return bool(re.search(r"[ymd]", cleaned)) and not re.search(r"[#0]", cleaned)


def _display_date(value: date, fmt: str) -> DisplayValue:
    if re.search(r"[hs]|am/pm", _LITERAL_TEXT.sub("", fmt).lower()):
        return DisplayValue(text=str(value), approximated=True)  # a time format: not covered
    day = value.date() if isinstance(value, datetime) else value
    parts = {
        "yyyy": f"{day.year:04d}",
        "yy": f"{day.year % 100:02d}",
        "mmmm": _MONTHS[day.month - 1],
        "mmm": _MONTHS[day.month - 1][:3],
        "mm": f"{day.month:02d}",
        "m": str(day.month),
        "dddd": _DAYS[day.weekday()],
        "ddd": _DAYS[day.weekday()][:3],
        "dd": f"{day.day:02d}",
        "d": str(day.day),
    }
    text = "".join(parts.get(t.lower(), _literal(t)) for t in _DATE_TOKEN.findall(fmt))
    return DisplayValue(text=text)


def _general(value: int | float) -> str:
    return str(value) if isinstance(value, int) else f"{value:.10g}"


def display_value(value: CellValue, number_format: str = "General") -> DisplayValue:
    if value is None:
        return DisplayValue(text="")
    if isinstance(value, bool):
        return DisplayValue(text="TRUE" if value else "FALSE")
    if isinstance(value, str):
        return DisplayValue(text=value)  # text stays as typed, whatever the format says
    if isinstance(value, date):
        if _is_date_format(number_format):
            return _display_date(value, number_format)
        return DisplayValue(text=str(value), approximated=True)
    if number_format.strip().lower() in {"general", "@", ""}:
        return DisplayValue(text=_general(value))
    return _display_number(value, number_format)
