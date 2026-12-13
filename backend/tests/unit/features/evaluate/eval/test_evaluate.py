from datetime import date
from pathlib import Path

from excelrag.features.evaluate.eval.dataset import load_questions
from excelrag.features.evaluate.eval.evaluate import evaluate
from excelrag.features.evaluate.eval.question import dump_jsonl
from excelrag.features.evaluate.eval.stub import STUB_NOTE, stub_pipeline
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.templates import build_questions


async def test_stub_evaluation_writes_report_with_question_and_category_rows(
    tmp_path: Path,
) -> None:
    questions = build_questions(build_data(SynthConfig()))
    questions_path = tmp_path / "questions.v1.jsonl"
    questions_path.write_text(dump_jsonl(questions), encoding="utf-8")

    report = await evaluate(
        stub_pipeline,
        load_questions(questions_path),
        out_dir=tmp_path / "reports",
        label="stub",
        day=date(2025, 1, 1),
        k=5,
        note=STUB_NOTE,
    )

    text = report.read_text(encoding="utf-8")
    assert report.name == "2025-01-01-stub.md"
    assert "Stub pipeline" in text
    assert "| exact_code_lookup | 6 |" in text  # per-category row
    assert all(f"| q{number:03d} |" in text for number in range(1, 31))  # per-question rows
    assert report.with_suffix(".json").exists()
