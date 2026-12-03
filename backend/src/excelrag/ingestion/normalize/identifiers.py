import re
import string
from typing import Literal

from pydantic import BaseModel, ConfigDict

from excelrag.core.errors import InvalidIdentifierError
from excelrag.ingestion.normalize.gst_states import GST_STATES

# GSTIN check character: value = index in this alphabet (0-9, then A-Z = 10-35).
CHECK_ALPHABET = string.digits + string.ascii_uppercase

_GSTIN_SHAPE = re.compile(r"^(?P<state>\d{2})[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
# 4th letter of a PAN = holder type: Person, Company, HUF, Firm, AOP, Trust, BOI, Local authority,
# Juridical person, Government.
_PAN_SHAPE = re.compile(r"^[A-Z]{3}[PCHFATBLJG][A-Z]\d{4}[A-Z]$")
_HSN_LENGTHS = {2, 4, 6, 8}

# Canonical columns whose values are codes. A code is never turned into a number or a date:
# exact codes must survive parsing unchanged, for keyword search (Slide 9).
CODE_COLUMNS = frozenset({"invoice_no", "voucher_no", "gstin", "hsn", "sku"})


def gstin_check_char(first_14: str) -> str:
    total = 0
    for i, char in enumerate(first_14):
        product = CHECK_ALPHABET.index(char) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return CHECK_ALPHABET[(36 - total % 36) % 36]


def is_valid_gstin(text: str) -> bool:
    """Shape, a known state code and the mod-36 check. Case is ignored; the text is not changed."""
    gstin = text.strip().upper()
    match = _GSTIN_SHAPE.match(gstin)
    return (
        match is not None
        and match["state"] in GST_STATES
        and gstin_check_char(gstin[:14]) == gstin[14]
    )


def gstin_state(text: str) -> str:
    if not is_valid_gstin(text):
        raise InvalidIdentifierError(f"not a valid GSTIN: {text!r}")
    return GST_STATES[text.strip()[:2]]


def is_valid_pan(text: str) -> bool:
    return _PAN_SHAPE.match(text.strip().upper()) is not None


def is_valid_hsn(text: str) -> bool:
    """HSN (goods) or SAC (services, 6 digits starting 99). Leading zeros matter: keep the text."""
    return text.isascii() and text.isdigit() and len(text) in _HSN_LENGTHS


class Code(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["gstin", "pan", "invoice_no"]
    value: str  # exactly as written in the cell: exact codes must survive for keyword search
    valid: bool


# One pass, in this order, so a PAN inside a GSTIN is not found twice.
# Invoice numbers are capital letters, then digit groups split by / or -; the last group has
# 3 or more digits (INV/24-25/0412, INV-2024-0412, SI/0412) or letters and 4 digits (INV0412).
# One letter is allowed only with two or more digit groups (V/24-25/0010), so `A-123` is no code.
_CODE_PATTERN = re.compile(
    r"(?P<gstin>(?i:\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b))"
    r"|(?P<pan>(?i:\b[A-Z]{5}\d{4}[A-Z]\b))"
    r"|(?P<invoice_no>\b(?:[A-Z]{2,6}(?:(?:[/\-]\d{1,8}){0,2}[/\-]\d{3,8}|\d{4,8})"
    r"|[A-Z](?:[/\-]\d{1,8}){1,2}[/\-]\d{3,8})(?!\w))"
)


def find_codes(text: str) -> list[Code]:
    codes: list[Code] = []
    for match in _CODE_PATTERN.finditer(text):
        kind = match.lastgroup
        value = match[0]
        if kind == "gstin":
            codes.append(Code(kind="gstin", value=value, valid=is_valid_gstin(value)))
        elif kind == "pan":
            codes.append(Code(kind="pan", value=value, valid=is_valid_pan(value)))
        else:
            codes.append(Code(kind="invoice_no", value=value, valid=True))
    return codes
