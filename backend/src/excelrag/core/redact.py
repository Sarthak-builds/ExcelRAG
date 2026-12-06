import re

# Personal identifiers are removed before text goes into a trace (architecture §13).
# The GSTIN rule runs first: a GSTIN contains a PAN.
_RULES = [
    (re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"), "[GSTIN]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"), "[PHONE]"),
]


def find_pii(text: str) -> list[str]:
    """Labels of the personal identifiers in `text`, one per match (same rules as `redact`)."""
    found: list[str] = []
    for pattern, label in _RULES:
        found += [label] * len(pattern.findall(text))
        text = pattern.sub(label, text)  # a GSTIN must not also count as a PAN
    return found


def redact(text: str) -> str:
    for pattern, label in _RULES:
        text = pattern.sub(label, text)
    return text
