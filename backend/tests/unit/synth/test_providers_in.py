import random
from datetime import date
from decimal import Decimal

from excelrag.synth.providers_in import format_inr, fy_period, generate_gstin, is_valid_gstin


def test_gstin_generator_produces_valid_checksum() -> None:
    rng = random.Random(42)

    gstins = [generate_gstin(rng) for _ in range(50)]

    assert all(len(g) == 15 and is_valid_gstin(g) for g in gstins)


def test_gstin_validator_accepts_known_valid_and_rejects_changed_code() -> None:
    # Sample GSTIN from the GST portal documentation: an independent source for the checksum.
    assert is_valid_gstin("27AAPFU0939F1ZV")
    assert not is_valid_gstin("27AAPFU0939F1ZW")


def test_inr_formatter_uses_indian_grouping() -> None:
    assert format_inr(Decimal("123456.78")) == "1,23,456.78"
    assert format_inr(Decimal("12345678.9")) == "1,23,45,678.90"
    assert format_inr(Decimal("999")) == "999.00"


def test_fy_period_starts_1_april() -> None:
    assert fy_period(2024) == (date(2024, 4, 1), date(2025, 3, 31))
