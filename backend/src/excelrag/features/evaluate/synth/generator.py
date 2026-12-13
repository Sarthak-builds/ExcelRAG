from pathlib import Path

from excelrag.features.evaluate.synth import inventory, ledger
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.ground_truth import GroundTruth
from excelrag.features.evaluate.synth.gst_sales import (
    FILE_NAME as GST_FILE,
)
from excelrag.features.evaluate.synth.gst_sales import (
    V2_FILE_NAME as GST_V2_FILE,
)
from excelrag.features.evaluate.synth.gst_sales import (
    column_totals,
    data_row,
    write_gst_workbook,
)


def generate_workbooks(config: SynthConfig, out_dir: Path) -> GroundTruth:
    data = build_data(config)
    files = [
        write_gst_workbook(data.invoices, out_dir, config),
        write_gst_workbook(data.revised_invoices, out_dir, config, name=GST_V2_FILE),
        inventory.write_inventory_workbook(data.skus, out_dir),
        ledger.write_ledger_workbook(data.entries, data.salaries, out_dir),
    ]
    return GroundTruth(
        files=files,
        totals={
            GST_FILE: column_totals(data.invoices),
            GST_V2_FILE: column_totals(data.revised_invoices),
            inventory.FILE_NAME: inventory.column_totals(data.skus),
            ledger.FILE_NAME: ledger.column_totals(data.entries),
        },
        v2_changed_rows=[data_row(config, i) for i in data.revised_indexes],
        invalid_gstin_invoices=data.invalid_gstin_invoices,
    )
