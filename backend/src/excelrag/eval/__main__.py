import asyncio
from datetime import date

import structlog

from excelrag.core.logging import configure_logging
from excelrag.core.paths import EVAL_REPORTS_DIR, QUESTIONS_FILE
from excelrag.eval.dataset import load_questions
from excelrag.eval.evaluate import evaluate
from excelrag.eval.stub import STUB_NOTE, stub_pipeline

# Only the stub exists until Phase 4. Real ablations (A0-A5) are added with their pipelines.
configure_logging("INFO")
report = asyncio.run(
    evaluate(
        stub_pipeline,
        load_questions(QUESTIONS_FILE),
        out_dir=EVAL_REPORTS_DIR,
        label="stub",
        day=date.today(),
        k=5,
        note=STUB_NOTE,
    )
)
structlog.get_logger().info("eval_report_written", path=str(report))
