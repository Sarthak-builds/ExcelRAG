import hashlib
import time
from decimal import Decimal
from pathlib import Path

import pandas as pd

from excelrag.synth.config import SynthConfig
from excelrag.synth.generator import generate_workbooks
from excelrag.synth.gst_sales import FILE_NAME as GST_FILE


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_generator_is_deterministic_for_seed(tmp_path: Path) -> None:
    first = generate_workbooks(SynthConfig(seed=42), tmp_path / "a")
    time.sleep(1.1)  # a clock leak (time stamps) shows only when the clock moves on
    second = generate_workbooks(SynthConfig(seed=42), tmp_path / "b")

    assert first.files == second.files
    for name in first.files:
        assert _sha256(tmp_path / "a" / name) == _sha256(tmp_path / "b" / name)


def test_ground_truth_totals_match_written_file(tmp_path: Path) -> None:
    truth = generate_workbooks(SynthConfig(), tmp_path)

    frame = pd.read_excel(tmp_path / GST_FILE)

    totals = truth.totals[GST_FILE]
    assert set(totals) == {"Taxable Value", "CGST", "SGST", "IGST", "Total"}
    for column, expected in totals.items():
        assert Decimal(str(round(float(frame[column].sum()), 2))) == expected
