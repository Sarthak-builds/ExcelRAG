import random
from dataclasses import dataclass

from excelrag.features.evaluate.synth import inventory, ledger
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.gst_sales import (
    Invoice,
    build_invoices,
    corrupt_gstins,
    revise_invoices,
)

_V2_REVISED_COUNT = 3


@dataclass(frozen=True)
class SynthData:
    """Everything the generator writes, as plain objects. No files, no I/O."""

    config: SynthConfig
    invoices: list[Invoice]
    revised_invoices: list[Invoice]  # the v2 workbook
    revised_indexes: list[int]
    invalid_gstin_invoices: list[str]
    skus: list[inventory.Sku]
    entries: list[ledger.Entry]
    salaries: list[ledger.Salary]


def build_data(config: SynthConfig) -> SynthData:
    rng = random.Random(config.seed)
    invoices, invalid = corrupt_gstins(
        rng, build_invoices(rng, config.invoices), config.invalid_gstins
    )
    revised, changed = revise_invoices(rng, invoices, _V2_REVISED_COUNT)
    return SynthData(
        config=config,
        invoices=invoices,
        revised_invoices=revised,
        revised_indexes=changed,
        invalid_gstin_invoices=invalid,
        skus=inventory.build_skus(rng, config.skus, config.injection_remark),
        entries=ledger.build_entries(rng, config.ledger_entries),
        salaries=ledger.build_salaries(rng),
    )
