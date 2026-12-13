import random

from excelrag.features.evaluate.synth.providers_in import generate_gstin
from excelrag.formats.identifiers import is_valid_gstin


def test_gstin_generator_produces_valid_checksum() -> None:
    rng = random.Random(42)

    gstins = [generate_gstin(rng) for _ in range(50)]

    assert all(len(g) == 15 and is_valid_gstin(g) for g in gstins)
