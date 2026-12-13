import pytest
from hypothesis import given
from hypothesis import strategies as st

from excelrag.features.query.retrieval.query import normalise_query


def test_devanagari_digits_become_ascii_when_question_has_them() -> None:
    assert normalise_query("बिल ०७ का टोटल").text == "बिल 07 का टोटल"


def test_rupee_sign_is_removed_when_amount_follows() -> None:
    assert normalise_query("invoices above ₹ 50,000").text == "invoices above 50,000"
    assert normalise_query("Rs.5000 se kam").text == "5000 se kam"


def test_lakh_amount_gets_number_when_unit_is_used() -> None:
    assert normalise_query("sales above ₹15 lakh").text == "sales above 15 lakh (1500000)"
    assert normalise_query("2.5 crore ka stock").text == "2.5 crore (25000000) ka stock"
    assert normalise_query("15 लाख से ज्यादा").text == "15 लाख (1500000) से ज्यादा"


@pytest.mark.parametrize(
    ("question", "code"),
    [
        ("Invoice INV/24-25/0007 ka buyer GSTIN kya hai?", "INV/24-25/0007"),
        ("SKU-0012 ka stock kitna hai?", "SKU-0012"),
        ("Which party is voucher V/24-25/0010 for?", "V/24-25/0010"),
        ("GSTIN 27AAPFU0939F1ZV ke invoices", "27AAPFU0939F1ZV"),
    ],
)
def test_codes_are_found_when_question_has_invoice_gstin_or_voucher(
    question: str, code: str
) -> None:
    result = normalise_query(question)
    assert result.codes == [code]
    assert code in result.text  # the code stays in the text, exactly as written


def test_bare_number_is_hsn_code_only_when_hsn_word_is_before_it() -> None:
    assert normalise_query("HSN 8471 ka rate").codes == ["8471"]
    assert normalise_query("sac code: 998313").codes == ["998313"]
    assert normalise_query("8471 units sold").codes == []


def test_hindi_text_is_unchanged_when_nothing_to_normalise() -> None:
    assert normalise_query("कुल बिक्री कितनी है").text == "कुल बिक्री कितनी है"


def test_original_question_is_kept_when_text_changes() -> None:
    assert normalise_query("₹ ०७").original == "₹ ०७"


@given(st.text(max_size=80))
def test_normalise_is_idempotent_for_any_text(text: str) -> None:
    once = normalise_query(text).text
    assert normalise_query(once).text == once
