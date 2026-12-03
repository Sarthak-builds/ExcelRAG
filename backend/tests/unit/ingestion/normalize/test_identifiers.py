import pytest

from excelrag.core.errors import InvalidIdentifierError
from excelrag.ingestion.normalize.identifiers import (
    Code,
    find_codes,
    gstin_check_char,
    gstin_state,
    is_valid_gstin,
    is_valid_hsn,
    is_valid_pan,
)

# Sample GSTIN from the GST portal documentation: an independent source for the checksum.
KNOWN_GSTIN = "27AAPFU0939F1ZV"


def with_check(first_14: str) -> str:
    return first_14 + gstin_check_char(first_14)


def test_is_valid_gstin_accepts_a_known_code_in_any_case() -> None:
    assert is_valid_gstin(KNOWN_GSTIN)
    assert is_valid_gstin(KNOWN_GSTIN.lower())
    assert is_valid_gstin(f"  {KNOWN_GSTIN} ")


@pytest.mark.parametrize(
    "text",
    [
        "27AAPFU0939F1ZW",  # wrong check character
        "27AAPFU0939F1Z",  # too short
        "27AAPFU0939F1ZVV",  # too long
        "",
        with_check("27AAPFU0939F1Y"),  # right checksum, but the 14th character must be Z
        with_check("27AAPFU09390F1"[:13] + "Z"),  # right checksum, but the PAN part has a bad shape
    ],
)
def test_is_valid_gstin_rejects_wrong_checksum_length_or_structure(text: str) -> None:
    assert not is_valid_gstin(text)


def test_is_valid_gstin_rejects_an_unknown_state_code() -> None:
    assert not is_valid_gstin(with_check("00AAPFU0939F1Z"))


def test_gstin_state_maps_the_state_code_to_the_state_name() -> None:
    assert gstin_state(KNOWN_GSTIN) == "Maharashtra"
    assert gstin_state(with_check("07AAPFU0939F1Z")) == "Delhi"


def test_gstin_state_raises_for_an_invalid_gstin() -> None:
    with pytest.raises(InvalidIdentifierError):
        gstin_state("27AAPFU0939F1ZW")


@pytest.mark.parametrize("text", ["AAPFU0939F", "aapfu0939f", "ABCPE1234D"])
def test_is_valid_pan_accepts_five_letters_four_digits_one_letter(text: str) -> None:
    assert is_valid_pan(text)


@pytest.mark.parametrize("text", ["AAPXU0939F", "AAPFU093F", "AAPFU09390", "", "AAPFU0939FF"])
def test_is_valid_pan_rejects_bad_shape_or_holder_type(text: str) -> None:
    assert not is_valid_pan(
        text
    )  # the 4th letter must be a holder type (P, C, H, F, A, T, B, L, J, G)


@pytest.mark.parametrize("text", ["04", "0402", "040210", "04021010", "998314"])
def test_is_valid_hsn_accepts_2_4_6_or_8_digits_and_keeps_leading_zeros(text: str) -> None:
    assert is_valid_hsn(text)


@pytest.mark.parametrize("text", ["", "4", "123", "1234567", "123456789", "ABCD", "04.02"])
def test_is_valid_hsn_rejects_other_lengths_and_non_digits(text: str) -> None:
    assert not is_valid_hsn(text)


def test_find_codes_returns_codes_unchanged_in_order_of_appearance() -> None:
    text = (
        "Paid vide INV/24-25/0412 by 27aapfu0939f1zv, PAN AAPFU0939F; "
        "ref SI/0412 and GST-2024-0412."
    )

    assert find_codes(text) == [
        Code(kind="invoice_no", value="INV/24-25/0412", valid=True),
        Code(kind="gstin", value="27aapfu0939f1zv", valid=True),
        Code(kind="pan", value="AAPFU0939F", valid=True),
        Code(kind="invoice_no", value="SI/0412", valid=True),
        Code(kind="invoice_no", value="GST-2024-0412", valid=True),
    ]


def test_find_codes_keeps_a_gstin_with_a_typo_and_marks_it_invalid() -> None:
    assert find_codes("buyer 27AAPFU0939F1ZW") == [
        Code(kind="gstin", value="27AAPFU0939F1ZW", valid=False)
    ]


def test_find_codes_ignores_plain_words_and_numbers() -> None:
    assert find_codes("Payment of 12,500 received on 01/04/2024 for CGST-9 and Dr-500") == []


def test_find_codes_reads_voucher_with_one_letter_when_it_has_two_digit_groups() -> None:
    assert [c.value for c in find_codes("voucher V/24-25/0010 paid")] == ["V/24-25/0010"]


def test_find_codes_ignores_one_letter_code_when_it_has_one_digit_group() -> None:
    assert find_codes("pack A-123 shipped") == []
