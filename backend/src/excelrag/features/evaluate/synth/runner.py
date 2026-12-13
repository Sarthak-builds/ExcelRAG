from pathlib import Path

from excelrag.features.evaluate.eval.question import dump_jsonl
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.evaluate.synth.templates import build_questions
from excelrag.features.evaluate.synth.templates_heldout import heldout_questions


def write_all(
    config: SynthConfig,
    out_dir: Path,
    questions_path: Path,
    questions_v2_path: Path | None = None,
    heldout_path: Path | None = None,
) -> None:
    generate_workbooks(config, out_dir)
    questions_path.parent.mkdir(parents=True, exist_ok=True)
    # LF line endings on every platform, so the committed file does not change per machine.
    questions_path.write_text(
        dump_jsonl(build_questions(build_data(config))), encoding="utf-8", newline="\n"
    )
    if questions_v2_path is not None:
        questions_v2_path.write_text(
            dump_jsonl(build_questions(build_data(config), version=2)),
            encoding="utf-8",
            newline="\n",
        )
    if heldout_path is not None:
        heldout_path.write_text(
            dump_jsonl(heldout_questions(build_data(config))), encoding="utf-8", newline="\n"
        )
