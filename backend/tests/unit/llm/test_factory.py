import pytest
from pydantic import SecretStr, ValidationError

from excelrag.core.config import Settings
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.factory import build_client
from excelrag.llm.google_client import GoogleClient

DB = SecretStr("postgresql+psycopg://x")


def _settings(**values: object) -> Settings:
    return Settings(_env_file=None, database_url=DB, **values)  # type: ignore[arg-type]


def test_no_client_is_built_when_no_key_is_set() -> None:
    settings = _settings()
    assert build_client(settings, "m") is None


def test_anthropic_client_is_built_when_provider_is_anthropic() -> None:
    settings = _settings(anthropic_api_key="k")
    assert isinstance(build_client(settings, "claude-x"), AnthropicClient)


def test_google_client_is_built_when_provider_is_google() -> None:
    settings = _settings(llm_provider="google", google_api_key="k", llm_model="gemini-x")
    assert isinstance(build_client(settings, "gemini-x"), GoogleClient)


def test_other_providers_key_is_ignored_when_provider_is_google() -> None:
    settings = _settings(llm_provider="google", anthropic_api_key="k", llm_model="gemini-x")
    assert build_client(settings, "gemini-x") is None


def test_settings_are_refused_when_provider_is_google_and_model_is_claude() -> None:
    with pytest.raises(ValidationError):
        _settings(llm_provider="google", google_api_key="k")


def test_empty_google_key_means_no_key() -> None:
    assert _settings(google_api_key="").google_api_key is None
