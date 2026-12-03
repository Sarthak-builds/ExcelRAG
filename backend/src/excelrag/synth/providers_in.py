import random
import string

from excelrag.ingestion.normalize.identifiers import CHECK_ALPHABET, gstin_check_char

_STATE_CODES = ("07", "24", "27", "29", "33")  # Delhi, Gujarat, Maharashtra, Karnataka, Tamil Nadu


def corrupt_gstin(gstin: str) -> str:
    """The same GSTIN with a wrong check character: a typo that the checksum catches."""
    wrong = CHECK_ALPHABET[(CHECK_ALPHABET.index(gstin[14]) + 1) % 36]
    return gstin[:14] + wrong


def generate_gstin(rng: random.Random) -> str:
    pan = (
        "".join(rng.choices(string.ascii_uppercase, k=5))
        + "".join(rng.choices(string.digits, k=4))
        + rng.choice(string.ascii_uppercase)
    )
    first_14 = rng.choice(_STATE_CODES) + pan + str(rng.randint(1, 9)) + "Z"
    return first_14 + gstin_check_char(first_14)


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
