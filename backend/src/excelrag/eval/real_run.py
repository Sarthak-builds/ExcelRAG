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
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.pricing import load_pricing
from excelrag.llm.replay import ReplayLLM
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.rerank import CrossEncoderReranker
from excelrag.retrieval.retriever import RetrieverConfig
from excelrag.routing.router import Router
from excelrag.services.answer_service import AnswerService
from excelrag.services.query_service import QueryService
from excelrag.tools.sql.catalog import TableInfo, permitted_tables
from excelrag.tools.sql.executor import SqlLimits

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
        config=RetrieverConfig(
            stage_size=settings.retrieval_stage_size, final_k=settings.retrieval_final_k
        ),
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
    the real model for prompts not yet recorded (needs ANTHROPIC_API_KEY)."""
    ctx = await _context(reuse)
    settings = ctx.settings
    inner = None
    if live:
        if settings.anthropic_api_key is None:
            raise SystemExit("--live needs ANTHROPIC_API_KEY in the environment")
        inner = AnthropicClient(settings.anthropic_api_key, settings.llm_model)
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


async def run_query(reuse: bool, live: bool) -> None:
    """Ablation A4: router, search, SQL tool and answers. Replies are replayed like in A3-answer."""
    ctx = await _context(reuse)
    settings = ctx.settings
    inner = None
    if live:
        if settings.anthropic_api_key is None:
            raise SystemExit("--live needs ANTHROPIC_API_KEY in the environment")
        inner = AnthropicClient(settings.anthropic_api_key, settings.llm_model)
    llm = ReplayLLM(EVAL_REPLIES_DIR / "A4.jsonl", settings.llm_model, inner=inner)
    retriever = build_retriever(
        "A3",
        sessions=ctx.sessions,
        embedder=ctx.embedder,
        reranker=ctx.reranker,
        config=ctx.config,
        codes_boost=settings.bm25_codes_boost,
    )

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return await permitted_tables(ctx.sessions, user)

    service = QueryService(
        Router(llm, settings.router_threshold),
        retriever,
        AnswerService(retriever, llm, model=settings.llm_model, pricing=load_pricing()),
        llm,
        tables_for,
        SqlLimits(
            timeout_seconds=settings.sql_timeout_seconds,
            memory_limit=settings.sql_memory_limit,
            max_rows=settings.sql_max_rows,
        ),
    )
    pipeline = build_query_pipeline(
        service, key_function("A3", ctx.corpus.keys), tenant_id=EVAL_TENANT
    )
    mode = "live" if live else "replayed"
    report = await evaluate(
        pipeline,
        load_questions(QUESTIONS_FILE),
        out_dir=EVAL_REPORTS_DIR,
        label="A4",
        day=date.today(),
        k=ctx.config.final_k,
        note=f"A4: router + search + SQL tool + answers from {settings.llm_model} ({mode}).",
    )
    log.info("eval_report_written", ablation="A4", path=str(report))
