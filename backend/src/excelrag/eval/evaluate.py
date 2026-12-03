from collections.abc import Sequence
from datetime import date
from pathlib import Path

from excelrag.eval.pipeline import Pipeline
from excelrag.eval.question import Question
from excelrag.eval.report import write_report
from excelrag.eval.runner import run_eval
from excelrag.eval.scoring import score_run


async def evaluate(
    pipeline: Pipeline,
    questions: Sequence[Question],
    *,
    out_dir: Path,
    label: str,
    day: date,
    k: int,
    note: str,
) -> Path:
    runs = await run_eval(pipeline, questions)
    scores = [score_run(run, k) for run in runs]
    return write_report(out_dir, label, day, k, note, scores)
