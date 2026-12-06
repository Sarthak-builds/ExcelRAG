import pytest

from excelrag.core.redact import redact


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("call 9876543210 now", "call [PHONE] now"),
        ("call +91 98765 43210 now", "call [PHONE] now"),
        ("mail asha@example.com please", "mail [EMAIL] please"),
        ("PAN AAPFU0939F here", "PAN [PAN] here"),
        ("GSTIN 27AAPFU0939F1ZV here", "GSTIN [GSTIN] here"),
    ],
)
def test_redact_hides_personal_identifiers(text: str, expected: str) -> None:
    assert redact(text) == expected


def test_redact_keeps_invoice_numbers_and_amounts_when_they_are_not_personal() -> None:
    text = "INV/24-25/0412 total 1,41,600.00 for SKU-0012"
    assert redact(text) == text


def test_redact_hides_gstin_before_its_pan_part_is_seen() -> None:
    assert redact("27AAPFU0939F1ZV and AAPFU0939F") == "[GSTIN] and [PAN]"
