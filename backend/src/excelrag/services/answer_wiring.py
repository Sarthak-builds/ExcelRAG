from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from excelrag.core.config import Settings
from excelrag.indexing.embedder import SentenceTransformerEmbedder
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.pricing import load_pricing
from excelrag.retrieval.keyword import PostgresKeywordIndex
from excelrag.retrieval.rerank import CrossEncoderReranker
from excelrag.retrieval.retriever import Retriever, RetrieverConfig
from excelrag.retrieval.vector import PostgresVectorIndex
from excelrag.services.answer_service import AnswerService


def build_answer_service(
    settings: Settings, sessions: async_sessionmaker[AsyncSession]
) -> AnswerService | None:
    """The full pipeline (A3 + generation). None when no API key is set: the API then answers 503
    on /v1/query and everything else still works. Models load on first use, not here."""
    if settings.anthropic_api_key is None:
        return None
    embedder = SentenceTransformerEmbedder(
        settings.embedding_model, settings.embedding_dimensions, settings.model_cache_dir
    )
    retriever = Retriever(
        embedder,
        PostgresVectorIndex(sessions),
        PostgresKeywordIndex(sessions, settings.bm25_codes_boost),
        CrossEncoderReranker(settings.rerank_model, settings.model_cache_dir),
        RetrieverConfig(
            stage_size=settings.retrieval_stage_size, final_k=settings.retrieval_final_k
        ),
    )
    llm = AnthropicClient(settings.anthropic_api_key, settings.llm_model)
    return AnswerService(retriever, llm, model=settings.llm_model, pricing=load_pricing())
