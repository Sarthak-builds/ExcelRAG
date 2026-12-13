import argparse
import asyncio
import sys
from datetime import date

import structlog

from excelrag.core.logging import configure_logging
from excelrag.core.paths import EVAL_REPORTS_DIR, QUESTIONS_FILE
from excelrag.features.evaluate.eval.ablations import ABLATIONS, Ablation
from excelrag.features.evaluate.eval.dataset import load_questions
from excelrag.features.evaluate.eval.evaluate import evaluate
from excelrag.features.evaluate.eval.stub import STUB_NOTE, stub_pipeline

log = structlog.get_logger()


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m excelrag.features.evaluate.eval")
    parser.add_argument(
        "--ablation",
        default="stub",
        help=(
            "stub (default), A0..A3 (several with commas, or all), "
            "A4 (router + SQL + answers) or A5 (A4 + plan step)"
        ),
    )
    parser.add_argument("--answers", action="store_true", help="A3 + generation (answer metrics)")
    parser.add_argument("--live", action="store_true", help="with --answers: call the real model")
    parser.add_argument(
        "--heldout",
        action="store_true",
        help="with A4/A5: use the held-out questions (own report and reply names)",
    )
    parser.add_argument(
        "--record-judge-items",
        action="store_true",
        help="replay A4 (both sets) and write the answers and sources a judge reads",
    )
    parser.add_argument("--reuse", action="store_true", help="skip indexing; reuse the last load")
    return parser.parse_args(argv)


async def _run_stub() -> None:
    report = await evaluate(
        stub_pipeline,
        load_questions(QUESTIONS_FILE),
        out_dir=EVAL_REPORTS_DIR,
        label="stub",
        day=date.today(),
        k=5,
        note=STUB_NOTE,
    )
    log.info("eval_report_written", path=str(report))


def _names(value: str) -> list[Ablation]:
    wanted = list(ABLATIONS) if value == "all" else [v.strip().upper() for v in value.split(",")]
    return [name for name in ABLATIONS if name in wanted]


def main(argv: list[str]) -> None:
    args = _parse(argv)
    configure_logging("INFO")
    # psycopg async cannot run on the Windows default (Proactor) loop.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    if args.record_judge_items:
        from excelrag.features.evaluate.eval.real_run import record_judge_items

        asyncio.run(record_judge_items(args.reuse), loop_factory=loop_factory)
        return
    if args.answers:
        from excelrag.features.evaluate.eval.real_run import run_answers

        asyncio.run(run_answers(args.reuse, args.live), loop_factory=loop_factory)
        return
    if args.ablation.upper() in ("A4", "A5"):
        from excelrag.features.evaluate.eval.real_run import run_query

        plan = args.ablation.upper() == "A5"
        asyncio.run(run_query(args.reuse, args.live, plan, args.heldout), loop_factory=loop_factory)
        return
    if args.ablation == "stub":
        asyncio.run(_run_stub())
        return
    names = _names(args.ablation)
    if not names:
        raise SystemExit(f"unknown ablation {args.ablation!r}; use stub, A0..A3 or all")
    from excelrag.features.evaluate.eval.real_run import run_ablations

    asyncio.run(run_ablations(names, args.reuse), loop_factory=loop_factory)


if __name__ == "__main__":
    main(sys.argv[1:])
