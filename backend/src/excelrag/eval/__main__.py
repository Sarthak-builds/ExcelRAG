import argparse
import asyncio
import sys
from datetime import date

import structlog

from excelrag.core.logging import configure_logging
from excelrag.core.paths import EVAL_REPORTS_DIR, QUESTIONS_FILE, SYNTH_OUT_DIR
from excelrag.eval.ablations import ABLATIONS, Ablation
from excelrag.eval.dataset import load_questions
from excelrag.eval.evaluate import evaluate
from excelrag.eval.loader import EVAL_TENANT, LoadedCorpus, load_corpus
from excelrag.eval.stub import STUB_NOTE, stub_pipeline

KEYS_FILE = SYNTH_OUT_DIR / "eval_corpus.json"  # which workbook id is which file (gitignored)
log = structlog.get_logger()


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m excelrag.eval")
    parser.add_argument(
        "--ablation",
        default="stub",
        help="stub (default), one of A0..A3, several separated by commas, or all",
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


async def _run_ablations(names: list[Ablation], reuse: bool) -> None:
    # Imported here: the stub run needs no models and no database.
    from excelrag.chunking.tokens import HfTokenCounter
    from excelrag.core.config import Settings
    from excelrag.db.session import create_engine, create_session_factory
    from excelrag.eval.ablations import build_pipeline
    from excelrag.indexing.embedder import SentenceTransformerEmbedder
    from excelrag.retrieval.rerank import CrossEncoderReranker
    from excelrag.retrieval.retriever import RetrieverConfig

    settings = Settings()
    sessions = create_session_factory(create_engine(settings.database_url))
    embedder = SentenceTransformerEmbedder(
        settings.embedding_model, settings.embedding_dimensions, settings.model_cache_dir
    )
    if reuse:
        corpus = LoadedCorpus.model_validate_json(KEYS_FILE.read_text(encoding="utf-8"))
    else:
        corpus = await load_corpus(
            sessions,
            embedder,
            HfTokenCounter(settings.embedding_model),
            SYNTH_OUT_DIR,
            budget=settings.chunk_token_budget,
            overlap=settings.chunk_overlap_rows,
        )
        KEYS_FILE.write_text(corpus.model_dump_json(), encoding="utf-8")
    reranker = CrossEncoderReranker(settings.rerank_model, settings.model_cache_dir)
    config = RetrieverConfig(
        stage_size=settings.retrieval_stage_size, final_k=settings.retrieval_final_k
    )
    questions = load_questions(QUESTIONS_FILE)
    for name in names:
        pipeline = build_pipeline(
            name,
            sessions=sessions,
            embedder=embedder,
            reranker=reranker,
            keys=corpus.keys,
            tenant_id=EVAL_TENANT,
            config=config,
            codes_boost=settings.bm25_codes_boost,
        )
        note = (
            f"Real retrieval on the synthetic corpus ({settings.embedding_model}, "
            f"budget {settings.chunk_token_budget}, final k {config.final_k})."
        )
        report = await evaluate(
            pipeline,
            questions,
            out_dir=EVAL_REPORTS_DIR,
            label=name,
            day=date.today(),
            k=config.final_k,
            note=note,
        )
        log.info("eval_report_written", ablation=name, path=str(report))


def _names(value: str) -> list[Ablation]:
    wanted = list(ABLATIONS) if value == "all" else [v.strip().upper() for v in value.split(",")]
    return [name for name in ABLATIONS if name in wanted]


def main(argv: list[str]) -> None:
    args = _parse(argv)
    configure_logging("INFO")
    if args.ablation == "stub":
        asyncio.run(_run_stub())
        return
    names = _names(args.ablation)
    if not names:
        raise SystemExit(f"unknown ablation {args.ablation!r}; use stub, A0..A3 or all")
    # psycopg async cannot run on the Windows default (Proactor) loop.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(_run_ablations(names, args.reuse), loop_factory=loop_factory)


if __name__ == "__main__":
    main(sys.argv[1:])
