import random
from pathlib import Path

from excelrag.synth.config import SynthConfig
from excelrag.synth.ground_truth import GroundTruth
from excelrag.synth.gst_sales import FILE_NAME as GST_FILE
from excelrag.synth.gst_sales import build_invoices, column_totals, write_gst_workbook


def generate_workbooks(config: SynthConfig, out_dir: Path) -> GroundTruth:
    rng = random.Random(config.seed)
    invoices = build_invoices(rng, config.invoices)
    files = [write_gst_workbook(invoices, out_dir)]
    return GroundTruth(files=files, totals={GST_FILE: column_totals(invoices)})
