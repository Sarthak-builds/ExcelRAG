from collections.abc import Sequence
from typing import Any, Literal, Protocol

from pydantic import BaseModel


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class LLMResult(BaseModel):
    """Free text, or parsed JSON when a `schema` was given. Never both."""

    text: str | None = None
    json_data: dict[str, Any] | None = None
    usage: Usage = Usage()


class LLMClient(Protocol):
    """The only way code talks to a language model. Async because it is network I/O."""

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult: ...
