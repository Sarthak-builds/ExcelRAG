import re
from decimal import Decimal

from pydantic import BaseModel

from excelrag.ingestion.normalize.identifiers import find_codes
from excelrag.ingestion.normalize.numbers_inr import parse_inr

# The question must be written like the cells it looks for (Slide 9): ASCII digits, no currency
# sign, and the number next to every lakh/crore amount. Codes are found, never changed.
_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_CURRENCY = re.compile(r"(?:₹|\brs\.?|\binr\b)\s*(?=\d)", re.IGNORECASE)
_AMOUNT = re.compile(
    r"(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>lakhs?|lacs?|crores?|लाख|करोड़|करोड)(?![A-Za-z])",
    re.IGNORECASE,
)
_HSN = re.compile(r"\b(?:hsn|sac)\b[\s:/-]*(?:code\b[\s:/-]*)?(?P<code>\d{8}|\d{6}|\d{4})\b", re.I)
_SPACES = re.compile(r"\s+")


class NormalisedQuery(BaseModel):
    original: str
    text: str  # what the searches use
    codes: list[str]  # exact codes of the question, for the BM25 `codes` clause


def _with_number(match: re.Match[str]) -> str:
    value = parse_inr(f"{match['number']} {match['unit']}")
    return f"{match[0]} ({format(value.normalize(), 'f') if value != Decimal(0) else '0'})"


def _find_codes(text: str) -> list[str]:
    found = [code.value for code in find_codes(text)]
    found += [match["code"] for match in _HSN.finditer(text)]
    return list(dict.fromkeys(found))


def normalise_query(question: str) -> NormalisedQuery:
    text = question.translate(_DEVANAGARI_DIGITS)
    text = _CURRENCY.sub("", text)
    text = _AMOUNT.sub(_with_number, text)
    text = _SPACES.sub(" ", text).strip()
    return NormalisedQuery(original=question, text=text, codes=_find_codes(text))
