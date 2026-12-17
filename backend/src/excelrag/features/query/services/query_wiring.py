from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.access.rule import SearchFilter
from excelrag.core.config import Settings
from excelrag.core.tracing import Tracing
from excelrag.embedding.embedder import SentenceTransformerEmbedder
from excelrag.features.query.orchestration.query_graph import TablesFor
from excelrag.features.query.retrieval.keyword import PostgresKeywordIndex
from excelrag.features.query.retrieval.rerank import CrossEncoderReranker
from excelrag.features.query.retrieval.retriever import Retriever, RetrieverConfig
from excelrag.features.query.retrieval.vector import PostgresVectorIndex
from excelrag.features.query.routing.router import Router
from excelrag.features.query.services.answer_service import AnswerService
from excelrag.features.query.services.query_service import QueryService
from excelrag.features.query.sql.catalog import TableInfo, permitted_tables
from excelrag.features.query.sql.executor import SqlLimits
from excelrag.llm.base import LLMClient
from excelrag.llm.factory import build_client
from excelrag.llm.middleware.stack import StackConfig, build_llm_stack
from excelrag.llm.pricing import load_pricing


def sql_limits(settings: Settings) -> SqlLimits:
    return SqlLimits(
        timeout_seconds=settings.sql_timeout_seconds,
        memory_limit=settings.sql_memory_limit,
        max_rows=settings.sql_max_rows,
    )


def tables_lookup(sessions: async_sessionmaker[AsyncSession], tables_dir: Path) -> TablesFor:
    """The tables a user may query: only these get a view (one place, used by API and eval)."""

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return await permitted_tables(sessions, user, tables_dir)

    return tables_for


def retriever_config(settings: Settings) -> RetrieverConfig:
    """The one place the search settings become a `RetrieverConfig` (API, MCP server and eval)."""
    return RetrieverConfig(
        stage_size=settings.retrieval_stage_size,
        final_k=settings.retrieval_final_k,
        rerank_timeout_seconds=settings.rerank_timeout_seconds,
    )


def build_retriever(
    settings: Settings, sessions: async_sessionmaker[AsyncSession], tracing: Tracing | None = None
) -> Retriever:
    """The search: embedder, both indexes, the reranker. Models load on first use."""
    embedder = SentenceTransformerEmbedder(
        settings.embedding_model, settings.embedding_dimensions, settings.model_cache_dir
    )
    return Retriever(
        embedder,
        PostgresVectorIndex(sessions),
        PostgresKeywordIndex(sessions, settings.bm25_codes_boost),
        CrossEncoderReranker(settings.rerank_model, settings.model_cache_dir),
        retriever_config(settings),
        tracing,
    )


def build_sql_llm(settings: Settings) -> LLMClient | None:
    """The answer model behind the full middleware stack. None when no API key is set."""
    main = build_client(settings, settings.llm_model)
    if main is None:
        return None
    fallback = (
        build_client(settings, settings.llm_fallback_model) if settings.llm_fallback_model else None
    )
    return build_llm_stack(
        main,
        fallback,
        config=StackConfig(
            retry_attempts=settings.llm_retry_attempts,
            max_calls=settings.llm_max_calls,
            max_tokens=settings.llm_max_tokens,
            pii_mode=settings.pii_mode,
        ),
    )


def assemble_query_service(
    settings: Settings,
    retriever: Retriever,
    llm: LLMClient,
    router_llm: LLMClient,
    tables_for: TablesFor,
    tracing: Tracing | None = None,
    plan_enabled: bool | None = None,
) -> QueryService:
    """The one place the pipeline parts are joined: router, search, SQL tool, answer. The API
    and the eval pass different adapters (real or replayed models, real or corpus indexes), but
    the settings that shape the pipeline (τ, router threshold, SQL limits, plan) are read here."""
    answers = AnswerService(
        retriever,
        llm,
        model=settings.llm_model,
        pricing=load_pricing(),
        tracing=tracing,
        decline_threshold=settings.decline_threshold,
    )
    return QueryService(
        Router(router_llm, settings.router_threshold),
        retriever,
        answers,
        llm,
        tables_for,
        sql_limits(settings),
        tracing,
        settings.plan_enabled if plan_enabled is None else plan_enabled,
    )


def build_query_service(
    settings: Settings, sessions: async_sessionmaker[AsyncSession], tracing: Tracing | None = None
) -> QueryService | None:
    """The full pipeline: router, search, SQL tool, answer. None when no API key is set: the API
    then answers 503 on /v1/query and everything else still works."""
    llm = build_sql_llm(settings)
    # The router may use a smaller model (its own config key); the default is the answer model.
    router_llm = build_client(settings, settings.router_model or settings.llm_model, max_tokens=256)
    if llm is None or router_llm is None:
        return None
    retriever = build_retriever(settings, sessions, tracing)
    return assemble_query_service(
        settings, retriever, llm, router_llm, tables_lookup(sessions, settings.tables_dir), tracing
    )


def build_memory_llm(settings: Settings) -> LLMClient | None:
    """The small model that rewrites follow-ups and summarises old turns. None without a key."""
    return build_client(settings, settings.router_model or settings.llm_model, max_tokens=512)
