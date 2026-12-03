import random
import string
from datetime import date
from decimal import Decimal

_CHECK_ALPHABET = string.digits + string.ascii_uppercase  # value = index, 0..35
_STATE_CODES = ("07", "24", "27", "29", "33")  # Delhi, Gujarat, Maharashtra, Karnataka, Tamil Nadu


def _check_char(first_14: str) -> str:
    total = 0
    for i, char in enumerate(first_14):
        product = _CHECK_ALPHABET.index(char) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return _CHECK_ALPHABET[(36 - total % 36) % 36]


def is_valid_gstin(gstin: str) -> bool:
    return (
        len(gstin) == 15
        and all(c in _CHECK_ALPHABET for c in gstin)
        and _check_char(gstin[:14]) == gstin[14]
    )


def corrupt_gstin(gstin: str) -> str:
    """The same GSTIN with a wrong check character: a typo that the checksum catches."""
    wrong = _CHECK_ALPHABET[(_CHECK_ALPHABET.index(gstin[14]) + 1) % 36]
    return gstin[:14] + wrong


def generate_gstin(rng: random.Random) -> str:
    pan = (
        "".join(rng.choices(string.ascii_uppercase, k=5))
        + "".join(rng.choices(string.digits, k=4))
        + rng.choice(string.ascii_uppercase)
    )
    first_14 = rng.choice(_STATE_CODES) + pan + str(rng.randint(1, 9)) + "Z"
    return first_14 + _check_char(first_14)


def format_inr(amount: Decimal) -> str:
    whole, fraction = f"{amount:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups: list[str] = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*groups, tail]) + "." + fraction


def fy_period(start_year: int) -> tuple[date, date]:
    """Financial year "FY start_year-(start_year+1)": 1 April to 31 March."""
    return date(start_year, 4, 1), date(start_year + 1, 3, 31)


# Hindi column headers, keyed by the English header the generator writes.
HINDI_HEADERS = {
    "Invoice No": "चालान संख्या",
    "Date": "दिनांक",
    "Buyer GSTIN": "खरीदार GSTIN",
    "Taxable Value": "कर योग्य मूल्य",
    "CGST": "CGST",
    "SGST": "SGST",
    "IGST": "IGST",
    "Total": "कुल राशि",
}
HINDI_TOTALS_LABEL = "कुल"
