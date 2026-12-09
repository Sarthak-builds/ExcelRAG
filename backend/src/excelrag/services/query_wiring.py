from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.config import Settings
from excelrag.core.tracing import Tracing
from excelrag.indexing.embedder import SentenceTransformerEmbedder
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.base import LLMClient
from excelrag.llm.middleware.stack import StackConfig, build_llm_stack
from excelrag.llm.pricing import load_pricing
from excelrag.orchestration.query_graph import TablesFor
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.keyword import PostgresKeywordIndex
from excelrag.retrieval.rerank import CrossEncoderReranker
from excelrag.retrieval.retriever import Retriever, RetrieverConfig
from excelrag.retrieval.vector import PostgresVectorIndex
from excelrag.routing.router import Router
from excelrag.services.answer_service import AnswerService
from excelrag.services.query_service import QueryService
from excelrag.tools.sql.catalog import TableInfo, permitted_tables
from excelrag.tools.sql.executor import SqlLimits


def sql_limits(settings: Settings) -> SqlLimits:
    return SqlLimits(
        timeout_seconds=settings.sql_timeout_seconds,
        memory_limit=settings.sql_memory_limit,
        max_rows=settings.sql_max_rows,
    )


def tables_lookup(sessions: async_sessionmaker[AsyncSession]) -> TablesFor:
    """The tables a user may query: only these get a view (one place, used by API and eval)."""

    async def tables_for(user: SearchFilter) -> list[TableInfo]:
        return await permitted_tables(sessions, user)

    return tables_for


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
        RetrieverConfig(
            stage_size=settings.retrieval_stage_size, final_k=settings.retrieval_final_k
        ),
        tracing,
    )


def build_sql_llm(settings: Settings) -> LLMClient | None:
    """The answer model behind the full middleware stack. None when no API key is set."""
    if settings.anthropic_api_key is None:
        return None
    return build_llm_stack(
        AnthropicClient(settings.anthropic_api_key, settings.llm_model),
        AnthropicClient(settings.anthropic_api_key, settings.llm_fallback_model)
        if settings.llm_fallback_model
        else None,
        config=StackConfig(
            retry_attempts=settings.llm_retry_attempts,
            max_calls=settings.llm_max_calls,
            max_tokens=settings.llm_max_tokens,
            pii_mode=settings.pii_mode,
        ),
    )


def build_query_service(
    settings: Settings, sessions: async_sessionmaker[AsyncSession], tracing: Tracing | None = None
) -> QueryService | None:
    """The full pipeline: router, search, SQL tool, answer. None when no API key is set: the API
    then answers 503 on /v1/query and everything else still works."""
    llm = build_sql_llm(settings)
    if llm is None or settings.anthropic_api_key is None:
        return None
    retriever = build_retriever(settings, sessions, tracing)
    # The router may use a smaller model (its own config key); the default is the answer model.
    router_llm = AnthropicClient(
        settings.anthropic_api_key, settings.router_model or settings.llm_model, max_tokens=256
    )
    answers = AnswerService(
        retriever,
        llm,
        model=settings.llm_model,
        pricing=load_pricing(),
        tracing=tracing,
        decline_threshold=settings.decline_threshold,
    )
    router = Router(router_llm, settings.router_threshold)
    return QueryService(
        router,
        retriever,
        answers,
        llm,
        tables_lookup(sessions),
        sql_limits(settings),
        tracing,
        settings.plan_enabled,
    )


def build_memory_llm(settings: Settings) -> LLMClient | None:
    """The small model that rewrites follow-ups and summarises old turns. None without a key."""
    if settings.anthropic_api_key is None:
        return None
    return AnthropicClient(
        settings.anthropic_api_key, settings.router_model or settings.llm_model, max_tokens=512
    )
