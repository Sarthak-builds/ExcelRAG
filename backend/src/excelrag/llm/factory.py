from excelrag.core.config import Settings
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.base import LLMClient
from excelrag.llm.google_client import GoogleClient


def build_client(settings: Settings, model: str, max_tokens: int = 1024) -> LLMClient | None:
    """One model client for the chosen provider (`LLM_PROVIDER`). None when its key is not set:
    the API then answers 503 on /v1/query and everything else still works."""
    if settings.llm_provider == "google":
        if settings.google_api_key is None:
            return None
        return GoogleClient(settings.google_api_key, model, max_tokens)
    if settings.anthropic_api_key is None:
        return None
    return AnthropicClient(settings.anthropic_api_key, model, max_tokens)
