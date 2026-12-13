import pytest
from pydantic import SecretStr

from excelrag.core.config import Settings
from excelrag.core.errors import RerankFallbackError
from excelrag.features.evaluate.eval.ablations import ensure_reranked
from excelrag.features.query.retrieval.retriever import RetrievalResult
from excelrag.features.query.services.query_wiring import retriever_config


def test_a3_run_stops_when_the_reranker_fell_back() -> None:
    found = RetrievalResult(stages={"final": []}, rerank_fallback=True)
    with pytest.raises(RerankFallbackError):
        ensure_reranked("A3", found)


def test_a3_run_goes_on_when_the_reranker_worked() -> None:
    ensure_reranked("A3", RetrievalResult(stages={"final": []}, rerank_fallback=False))


def test_other_ablations_ignore_the_flag_when_they_have_no_reranker() -> None:
    ensure_reranked("A2", RetrievalResult(stages={"final": []}, rerank_fallback=True))


def test_retriever_config_takes_the_rerank_timeout_from_settings() -> None:
    settings = Settings(
        _env_file=None, database_url=SecretStr("postgresql+psycopg://x"), rerank_timeout_seconds=90
    )
    assert retriever_config(settings).rerank_timeout_seconds == 90
