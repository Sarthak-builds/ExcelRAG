from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import BaseModel, SecretStr

from excelrag.core.errors import LLMError
from excelrag.llm.anthropic_client import AnthropicClient
from excelrag.llm.base import Message


class _Reply(BaseModel):
    answer: str


class _FakeSdk:
    """Stands in for `anthropic.AsyncAnthropic`: records the call, returns a scripted reply."""

    def __init__(self, content: list[Any] | None = None, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._content, self._error = content or [], error
        self.messages = SimpleNamespace(create=self._create)

    async def _create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(
            content=self._content, usage=SimpleNamespace(input_tokens=11, output_tokens=7)
        )


def _client(sdk: _FakeSdk) -> AnthropicClient:
    return AnthropicClient(SecretStr("k"), "model-x", max_tokens=100, sdk=sdk)


async def test_complete_returns_text_and_usage_when_no_schema_is_given() -> None:
    sdk = _FakeSdk([SimpleNamespace(type="text", text="hello")])
    result = await _client(sdk).complete([Message(role="user", content="hi")])
    assert (result.text, result.usage.input_tokens, result.usage.output_tokens) == ("hello", 11, 7)


async def test_complete_sends_system_message_apart_when_messages_have_a_system_role() -> None:
    sdk = _FakeSdk([SimpleNamespace(type="text", text="ok")])
    messages = [Message(role="system", content="rules"), Message(role="user", content="q")]
    await _client(sdk).complete(messages)
    assert sdk.calls[0]["system"] == "rules"
    assert sdk.calls[0]["messages"] == [{"role": "user", "content": "q"}]
    assert sdk.calls[0]["model"] == "model-x"


async def test_complete_returns_json_when_schema_is_given() -> None:
    sdk = _FakeSdk([SimpleNamespace(type="tool_use", input={"answer": "42"})])
    result = await _client(sdk).complete([Message(role="user", content="q")], schema=_Reply)
    assert result.json_data == {"answer": "42"}
    assert sdk.calls[0]["tool_choice"] == {"type": "tool", "name": "respond"}


async def test_complete_raises_llm_error_when_the_service_fails() -> None:
    request = httpx2.Request("POST", "https://api.anthropic.com")
    sdk = _FakeSdk(error=anthropic.APIConnectionError(request=request))
    with pytest.raises(LLMError):
        await _client(sdk).complete([Message(role="user", content="q")])
