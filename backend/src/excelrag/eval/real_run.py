from dataclasses import dataclass
from datetime import date

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.chunking.tokens import HfTokenCounter
from excelrag.core.config import Settings
from excelrag.core.paths import EVAL_REPLIES_DIR, EVAL_REPORTS_DIR, QUESTIONS_FILE, SYNTH_OUT_DIR
from excelrag.db.session import create_engine, create_session_factory
from excelrag.eval.ablations import Ablation, build_pipeline, build_retriever, key_function
from excelrag.eval.answer_pipeline import build_answer_pipeline
from excelrag.eval.dataset import load_questions
from excelrag.eval.evaluate import evaluate
from excelrag.eval.loader import EVAL_TENANT, LoadedCorpus, load_corpus
from excelrag.eval.query_pipeline import build_query_pipeline
from excelrag.indexing.embedder import SentenceTransformerEmbedder
from excelrag.llm.base import LLMClient
from excelrag.llm.factory import build_client
from excelrag.llm.middleware.retry import RetryingLLM
from excelrag.llm.pricing import load_pricing
from excelrag.llm.replay import ReplayLLM
from excelrag.retrieval.rerank import CrossEncoderReranker
from excelrag.retrieval.retriever import RetrieverConfig
from excelrag.routing.router import Router
from excelrag.services.answer_service import AnswerService
from excelrag.services.query_service import QueryService
from excelrag.services.query_wiring import retriever_config, sql_limits, tables_lookup

KEYS_FILE = SYNTH_OUT_DIR / "eval_corpus.json"  # which workbook id is which file (gitignored)
ANSWER_LABEL = "A3-answer"
log = structlog.get_logger()


@dataclass
class _Context:
    settings: Settings
    sessions: async_sessionmaker[AsyncSession]
    embedder: SentenceTransformerEmbedder
    reranker: CrossEncoderReranker
    config: RetrieverConfig
    corpus: LoadedCorpus


# A provider can answer "high demand" (503) or "slow down" (429) for a while. A live eval run makes
# many calls, so it waits and tries again (2, 4, 8, 16, 32 s) instead of losing the whole run.
LIVE_RETRY_ATTEMPTS = 6
LIVE_RETRY_DELAY_SECONDS = 2.0


def live_client(settings: Settings) -> LLMClient:
    """The real model for a `--live` run, with retry and backoff. No key: the run stops."""
    client = build_client(settings, settings.llm_model)
    if client is None:
        raise SystemExit("--live needs the API key of LLM_PROVIDER in the environment")
    return RetryingLLM(client, LIVE_RETRY_ATTEMPTS, LIVE_RETRY_DELAY_SECONDS)


async def _context(reuse: bool) -> _Context:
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
            tables_dir=settings.tables_dir,
        )
        KEYS_FILE.write_text(corpus.model_dump_json(), encoding="utf-8")
    return _Context(
        settings=settings,
        sessions=sessions,
        embedder=embedder,
        reranker=CrossEncoderReranker(settings.rerank_model, settings.model_cache_dir),
        config=retriever_config(settings),
        corpus=corpus,
    )


async def run_ablations(names: list[Ablation], reuse: bool) -> None:
    ctx = await _context(reuse)
    questions = load_questions(QUESTIONS_FILE)
    for name in names:
        pipeline = build_pipeline(
            name,
            sessions=ctx.sessions,
            embedder=ctx.embedder,
            reranker=ctx.reranker,
            keys=ctx.corpus.keys,
            tenant_id=EVAL_TENANT,
            config=ctx.config,
            codes_boost=ctx.settings.bm25_codes_boost,
        )
        note = (
            f"Real retrieval on the synthetic corpus ({ctx.settings.embedding_model}, "
            f"budget {ctx.settings.chunk_token_budget}, final k {ctx.config.final_k})."
        )
        report = await evaluate(
            pipeline,
            questions,
            out_dir=EVAL_REPORTS_DIR,
            label=name,
            day=date.today(),
            k=ctx.config.final_k,
            note=note,
        )
        log.info("eval_report_written", ablation=name, path=str(report))


async def run_answers(reuse: bool, live: bool) -> None:
    """A3 retrieval plus generation. Replies are replayed from a committed file; `live` calls
    the real model for prompts not yet recorded (needs the API key of LLM_PROVIDER)."""
    ctx = await _context(reuse)
    settings = ctx.settings
    inner = None
    if live:
        inner = live_client(settings)
    llm = ReplayLLM(EVAL_REPLIES_DIR / f"{ANSWER_LABEL}.jsonl", settings.llm_model, inner=inner)
    retriever = build_retriever(
        "A3",
        sessions=ctx.sessions,
        embedder=ctx.embedder,
        reranker=ctx.reranker,
        config=ctx.config,
        codes_boost=settings.bm25_codes_boost,
    )
    service = AnswerService(retriever, llm, model=settings.llm_model, pricing=load_pricing())
    pipeline = build_answer_pipeline(
        retriever, service, key_function("A3", ctx.corpus.keys), EVAL_TENANT
    )
    mode = "live" if live else "replayed"
    report = await evaluate(
        pipeline,
        load_questions(QUESTIONS_FILE),
        out_dir=EVAL_REPORTS_DIR,
        label=ANSWER_LABEL,
        day=date.today(),
        k=ctx.config.final_k,
        note=f"A3 retrieval + answers from {settings.llm_model} ({mode}).",
    )
    log.info("eval_report_written", ablation=ANSWER_LABEL, path=str(report))


async def run_query(reuse: bool, live: bool, plan: bool = False) -> None:
    """Ablation A4: router, search, SQL tool and answers. Replies are replayed like in A3-answer.
    With `plan` it is A5: the same, plus a plan step before SQL (ADR-0010). The only difference
    is that one switch, so A5 minus A4 is the effect of the plan."""
    label = "A5" if plan else "A4"
    ctx = await _context(reuse)
    settings = ctx.settings
    inner = None
    if live:
        inner = live_client(settings)
    llm = ReplayLLM(EVAL_REPLIES_DIR / f"{label}.jsonl", settings.llm_model, inner=inner)
    retriever = build_retriever(
        "A3",
        sessions=ctx.sessions,
        embedder=ctx.embedder,
        reranker=ctx.reranker,
        config=ctx.config,
        codes_boost=settings.bm25_codes_boost,
    )

    service = QueryService(
        Router(llm, settings.router_threshold),
        retriever,
        AnswerService(retriever, llm, model=settings.llm_model, pricing=load_pricing()),
        llm,
        tables_lookup(ctx.sessions),
        sql_limits(settings),
        plan_enabled=plan,
    )
    pipeline = build_query_pipeline(
        service, key_function("A3", ctx.corpus.keys), tenant_id=EVAL_TENANT
    )
    mode = "live" if live else "replayed"
    report = await evaluate(
        pipeline,
        load_questions(QUESTIONS_FILE),
        out_dir=EVAL_REPORTS_DIR,
        label=label,
        day=date.today(),
        k=ctx.config.final_k,
        note=f"{label}: router + search + SQL tool"
        f"{' + plan' if plan else ''} + answers from {settings.llm_model} ({mode}).",
    )
    log.info("eval_report_written", ablation=label, path=str(report))
