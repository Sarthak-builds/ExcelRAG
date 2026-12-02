import random
from pathlib import Path

from excelrag.synth import inventory, ledger
from excelrag.synth.config import SynthConfig
from excelrag.synth.ground_truth import GroundTruth
from excelrag.synth.gst_sales import (
    FILE_NAME as GST_FILE,
)
from excelrag.synth.gst_sales import (
    V2_DIR,
    build_invoices,
    column_totals,
    corrupt_gstins,
    data_row,
    revise_invoices,
    write_gst_workbook,
)

_V2_REVISED_COUNT = 3


def generate_workbooks(config: SynthConfig, out_dir: Path) -> GroundTruth:
    rng = random.Random(config.seed)
    invoices, invalid = corrupt_gstins(
        rng, build_invoices(rng, config.invoices), config.invalid_gstins
    )
    revised, changed = revise_invoices(rng, invoices, _V2_REVISED_COUNT)
    skus = inventory.build_skus(rng, config.skus)
    entries = ledger.build_entries(rng, config.ledger_entries)
    v2_file = f"{V2_DIR}/{GST_FILE}"
    files = [
        write_gst_workbook(invoices, out_dir, config),
        write_gst_workbook(revised, out_dir, config, name=v2_file),
        inventory.write_inventory_workbook(skus, out_dir),
        ledger.write_ledger_workbook(entries, out_dir),
    ]
    return GroundTruth(
        files=files,
        totals={
            GST_FILE: column_totals(invoices),
            v2_file: column_totals(revised),
            inventory.FILE_NAME: inventory.column_totals(skus),
            ledger.FILE_NAME: ledger.column_totals(entries),
        },
        v2_changed_rows=[data_row(config, i) for i in changed],
        invalid_gstin_invoices=invalid,
    )
