from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from excelrag.core.errors import InvalidNumberError
from excelrag.ingestion.normalize.numbers_inr import format_inr, parse_inr


@pytest.mark.parametrize(
    "text",
    ["₹1,23,456.78", "Rs. 1,23,456.78", "Rs 1,23,456.78", "INR 123456.78", "1,23,456.78"],
)
def test_parse_inr_reads_currency_markers_and_indian_grouping(text: str) -> None:
    assert parse_inr(text) == Decimal("123456.78")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1.5 lakh", "150000"),
        ("1.5 lakhs", "150000"),
        ("1.5 L", "150000"),
        ("15 लाख", "1500000"),
        ("2.3 crore", "23000000"),
        ("2.3 Cr", "23000000"),  # Cr is always crore; credit is written "credit"
        ("2.3 करोड़", "23000000"),
        ("₹1,25,000.50", "125000.50"),
    ],
)
def test_parse_inr_reads_lakh_and_crore_words(text: str, expected: str) -> None:
    assert parse_inr(text) == Decimal(expected)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("२.३ करोड़", "23000000"), ("१,२३,४५६.७८", "123456.78"), ("₹ १५ लाख", "1500000")],
)
def test_parse_inr_reads_devanagari_digits(text: str, expected: str) -> None:
    assert parse_inr(text) == Decimal(expected)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("(12,500)", "-12500"),
        ("-12,500", "-12500"),
        ("₹(1,23,456.78)", "-123456.78"),
        ("-₹1,000", "-1000"),
    ],
)
def test_parse_inr_reads_negative_forms(text: str, expected: str) -> None:
    assert parse_inr(text) == Decimal(expected)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("12,500 Dr", "12500"), ("12,500 debit", "12500"), ("12,500 credit", "-12500")],
)
def test_parse_inr_dr_is_positive_and_credit_negative_by_default(text: str, expected: str) -> None:
    assert parse_inr(text) == Decimal(expected)


def test_parse_inr_dr_and_credit_sign_is_configurable() -> None:
    assert parse_inr("12,500 Dr", dr_positive=False) == Decimal("-12500")
    assert parse_inr("12,500 credit", dr_positive=False) == Decimal("12500")


@pytest.mark.parametrize("text", ["", "abc", "₹", "1.2.3", "12 widgets", "1,2x", "lakh"])
def test_parse_inr_raises_typed_error_when_text_is_not_a_number(text: str) -> None:
    with pytest.raises(InvalidNumberError):
        parse_inr(text)


@given(
    st.decimals(min_value=Decimal("-9999999999.99"), max_value=Decimal("9999999999.99"), places=2)
)
def test_parse_inr_reads_back_what_format_inr_writes(amount: Decimal) -> None:
    assert parse_inr(format_inr(amount)) == amount


def test_format_inr_uses_indian_grouping() -> None:
    assert format_inr(Decimal("123456.78")) == "1,23,456.78"
    assert format_inr(Decimal("12345678.9")) == "1,23,45,678.90"
    assert format_inr(Decimal("999")) == "999.00"


@pytest.mark.parametrize(
    ("amount", "expected"),
    [("-12345", "-12,345.00"), ("-123456.78", "-1,23,456.78"), ("-999", "-999.00")],
)
def test_format_inr_keeps_the_minus_sign_in_front_of_the_digits(amount: str, expected: str) -> None:
    assert format_inr(Decimal(amount)) == expected


def test_find_numbers_reads_indian_grouping_decimals_and_lakh_units_in_text() -> None:
    from excelrag.ingestion.normalize.numbers_inr import find_numbers

    found = find_numbers("Total 1,41,600.00 and rate 5.5 or ₹1.416 lakh, row 7")
    assert Decimal("141600.00") in found
    assert Decimal("5.5") in found
    assert Decimal("141600") in found  # 1.416 lakh
    assert Decimal("7") in found
