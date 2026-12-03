import random

from excelrag.synth.providers_in import generate_gstin, is_valid_gstin


def test_gstin_generator_produces_valid_checksum() -> None:
    rng = random.Random(42)

    gstins = [generate_gstin(rng) for _ in range(50)]

    assert all(len(g) == 15 and is_valid_gstin(g) for g in gstins)


def test_gstin_validator_accepts_known_valid_and_rejects_changed_code() -> None:
    # Sample GSTIN from the GST portal documentation: an independent source for the checksum.
    assert is_valid_gstin("27AAPFU0939F1ZV")
    assert not is_valid_gstin("27AAPFU0939F1ZW")
