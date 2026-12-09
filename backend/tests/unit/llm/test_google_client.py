from types import SimpleNamespace
from typing import Any

import pytest
from google.genai import errors
from pydantic import BaseModel, SecretStr

from excelrag.core.errors import LLMError
from excelrag.llm.base import Message
from excelrag.llm.google_client import GoogleClient


class _Reply(BaseModel):
    answer: str


class _FakeSdk:
    """Stands in for `genai.Client`: records the call, returns a scripted reply."""

    def __init__(self, text: str = "", error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._text, self._error = text, error
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._generate))

    async def _generate(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        usage = SimpleNamespace(prompt_token_count=11, candidates_token_count=7)
        return SimpleNamespace(text=self._text, usage_metadata=usage)


def _client(sdk: _FakeSdk) -> GoogleClient:
    return GoogleClient(SecretStr("k"), "model-x", max_tokens=100, sdk=sdk)


async def test_complete_returns_text_and_usage_when_no_schema_is_given() -> None:
    result = await _client(_FakeSdk("hello")).complete([Message(role="user", content="hi")])
    assert (result.text, result.usage.input_tokens, result.usage.output_tokens) == ("hello", 11, 7)


async def test_complete_sends_system_message_apart_when_messages_have_a_system_role() -> None:
    sdk = _FakeSdk("ok")
    await _client(sdk).complete(
        [Message(role="system", content="rules"), Message(role="user", content="q")]
    )
    call = sdk.calls[0]
    assert call["config"].system_instruction == "rules"
    assert [c.parts[0].text for c in call["contents"]] == ["q"]


async def test_complete_maps_assistant_role_to_model_when_history_has_one() -> None:
    sdk = _FakeSdk("ok")
    await _client(sdk).complete(
        [Message(role="user", content="a"), Message(role="assistant", content="b")]
    )
    assert [c.role for c in sdk.calls[0]["contents"]] == ["user", "model"]


async def test_complete_returns_parsed_json_when_a_schema_is_given() -> None:
    sdk = _FakeSdk('{"answer": "42"}')
    result = await _client(sdk).complete([Message(role="user", content="q")], schema=_Reply)
    assert result.json_data == {"answer": "42"}
    config = sdk.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema["properties"]["answer"]["type"] == "string"


async def test_complete_raises_llm_error_when_reply_is_not_json_for_a_schema() -> None:
    with pytest.raises(LLMError):
        await _client(_FakeSdk("not json")).complete(
            [Message(role="user", content="q")], schema=_Reply
        )


async def test_complete_raises_llm_error_when_reply_is_empty() -> None:
    with pytest.raises(LLMError):
        await _client(_FakeSdk("")).complete([Message(role="user", content="q")], schema=_Reply)


async def test_complete_raises_llm_error_when_the_api_fails() -> None:
    error = errors.APIError(500, {"error": {"message": "boom"}})
    with pytest.raises(LLMError):
        await _client(_FakeSdk(error=error)).complete([Message(role="user", content="q")])
