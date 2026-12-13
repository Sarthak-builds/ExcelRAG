import pytest
from pydantic import SecretStr

from excelrag.core.config import Settings
from excelrag.features.evaluate.eval.real_run import live_client
from excelrag.llm.middleware.retry import RetryingLLM


def _settings(**values: object) -> Settings:
    return Settings(_env_file=None, database_url=SecretStr("postgresql+psycopg://x"), **values)  # type: ignore[arg-type]


def test_live_client_retries_when_a_key_is_set() -> None:
    client = live_client(_settings(anthropic_api_key="k"))
    assert isinstance(client, RetryingLLM)


def test_live_client_stops_the_run_when_no_key_is_set() -> None:
    with pytest.raises(SystemExit):
        live_client(_settings())
