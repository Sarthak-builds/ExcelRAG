from collections.abc import Sequence
from typing import Any

import anthropic
from pydantic import BaseModel, SecretStr

from excelrag.core.errors import LLMError
from excelrag.llm.base import LLMResult, Message, Usage

_TOOL = "respond"  # a forced tool call is how the model returns JSON that fits a schema


class AnthropicClient:
    """`LLMClient` for the Anthropic API. The model ID comes from config, never from code."""

    def __init__(
        self, api_key: SecretStr, model: str, max_tokens: int = 1024, sdk: Any | None = None
    ) -> None:
        self._model = model
        self._max_tokens = max_tokens
        self._sdk = sdk or anthropic.AsyncAnthropic(api_key=api_key.get_secret_value())

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        request: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": [
                {"role": m.role, "content": m.content} for m in messages if m.role != "system"
            ],
        }
        if system:
            request["system"] = system
        if schema is not None:
            request["tools"] = [
                {
                    "name": _TOOL,
                    "description": "Give the answer.",
                    "input_schema": schema.model_json_schema(),
                }
            ]
            request["tool_choice"] = {"type": "tool", "name": _TOOL}
        try:
            response = await self._sdk.messages.create(**request)
        except anthropic.APIError as error:
            raise LLMError(str(error)) from error
        usage = Usage(
            input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens
        )
        if schema is not None:
            block = next((b for b in response.content if b.type == "tool_use"), None)
            if block is None:
                raise LLMError("the model gave no structured answer")
            return LLMResult(json_data=dict(block.input), usage=usage)
        text = "".join(b.text for b in response.content if b.type == "text")
        return LLMResult(text=text, usage=usage)
