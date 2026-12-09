import json
from collections.abc import Sequence
from typing import Any

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, SecretStr

from excelrag.core.errors import LLMError
from excelrag.llm.base import LLMResult, Message, Usage


class GoogleClient:
    """`LLMClient` for the Gemini API. The model ID comes from config, never from code.
    A schema is sent as JSON schema with a JSON mime type: the reply is JSON that fits it."""

    def __init__(
        self, api_key: SecretStr, model: str, max_tokens: int = 1024, sdk: Any | None = None
    ) -> None:
        self._model = model
        self._max_tokens = max_tokens
        self._sdk = sdk or genai.Client(api_key=api_key.get_secret_value())

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        contents = [
            types.Content(
                role="model" if m.role == "assistant" else "user",
                parts=[types.Part(text=m.content)],
            )
            for m in messages
            if m.role != "system"
        ]
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            max_output_tokens=self._max_tokens,
            response_mime_type="application/json" if schema else None,
            response_json_schema=schema.model_json_schema() if schema else None,
        )
        try:
            response = await self._sdk.aio.models.generate_content(
                model=self._model, contents=contents, config=config
            )
        except errors.APIError as error:
            raise LLMError(str(error)) from error
        meta = response.usage_metadata
        usage = Usage(
            input_tokens=getattr(meta, "prompt_token_count", 0) or 0,
            output_tokens=getattr(meta, "candidates_token_count", 0) or 0,
        )
        text = response.text or ""
        if schema is None:
            return LLMResult(text=text, usage=usage)
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise LLMError("the model gave no structured answer") from error
        if not isinstance(data, dict):
            raise LLMError("the model gave no structured answer")
        return LLMResult(json_data=data, usage=usage)
