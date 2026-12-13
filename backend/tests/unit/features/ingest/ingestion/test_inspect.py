from collections.abc import Callable
from pathlib import Path

import pytest
from syrupy.assertion import SnapshotAssertion

from excelrag.cli import main
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.ingest.ingestion.inspection import render_inspection
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from tests.fixtures import workbooks

Builder = Callable[[Path], Path]

FIXTURES: dict[str, Builder] = {
    "spanning_header": workbooks.spanning_header,
    "spanning_row_label": workbooks.spanning_row_label,
    "merged_block_in_data": workbooks.merged_block_in_data,
    "two_tables": workbooks.two_tables,
    "formula_without_cached_value": workbooks.formula_without_cached_value,
    "hidden_parts": workbooks.hidden_parts,
    "number_formats": workbooks.number_formats,
    "text_dates": workbooks.text_dates,
    "tally_ledger": workbooks.tally_ledger,
    "gst_return": workbooks.gst_return,
    "stock_register": workbooks.stock_register,
}

SYNTH_CONFIGS = {
    "plain": SynthConfig(invoices=8, skus=20, ledger_entries=8),
    "messy": SynthConfig(
        invoices=8,
        skus=20,
        ledger_entries=8,
        merged_title=True,
        hindi_headers=True,
        totals_row=True,
    ),
}


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_inspect_output_matches_snapshot_for_every_hand_made_fixture(
    name: str, tmp_path: Path, snapshot: SnapshotAssertion
) -> None:
    path = FIXTURES[name](tmp_path / f"{name}.xlsx")

    assert render_inspection(parse_workbook(path)) == snapshot


def test_inspect_output_matches_snapshot_for_a_csv_file(
    tmp_path: Path, snapshot: SnapshotAssertion
) -> None:
    path = workbooks.semicolon_csv(tmp_path / "items.csv")

    assert render_inspection(parse_workbook(path)) == snapshot


@pytest.mark.parametrize("config_name", sorted(SYNTH_CONFIGS))
def test_inspect_output_matches_snapshot_for_every_synthetic_workbook(
    config_name: str, tmp_path: Path, snapshot: SnapshotAssertion
) -> None:
    generate_workbooks(SYNTH_CONFIGS[config_name], tmp_path)
    paths = sorted(p for p in tmp_path.rglob("*.xlsx"))

    report = "\n".join(render_inspection(parse_workbook(p)) for p in paths)

    assert report == snapshot


def test_cli_inspect_prints_schema_cards(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = workbooks.two_tables(tmp_path / "t.xlsx")

    code = main(["inspect", str(path)])

    assert code == 0
    output = capsys.readouterr().out
    assert "Table Reports!A1:B3" in output
    assert "Invoice No -> invoice_no" in output


def test_cli_inspect_says_why_a_file_was_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["inspect", str(workbooks.zip_bomb(tmp_path / "bomb.xlsx"))])

    assert code == 1
    assert "rejected" in capsys.readouterr().err.lower()


def test_cli_inspect_says_when_the_file_does_not_exist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["inspect", str(tmp_path / "missing.xlsx")])

    assert code == 2
    assert "not found" in capsys.readouterr().err.lower()
