import json
import re

from pydantic import BaseModel, ValidationError, model_validator

from excelrag.core.errors import InvalidAnswerError
from excelrag.llm.base import LLMResult

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class Claim(BaseModel):
    text: str
    sources: list[str]  # labels such as "S1"
    values: list[str] = []  # numbers and codes the claim states, as written in the answer


class Answer(BaseModel):
    """What the model must return (architecture §10.1)."""

    answer: str
    claims: list[Claim] = []
    declined: bool = False
    decline_reason: str | None = None

    @model_validator(mode="after")
    def _decline_needs_a_reason(self) -> "Answer":
        if self.declined and not self.decline_reason:
            raise ValueError("a declined answer needs a decline_reason")
        return self


def parse_answer(result: LLMResult) -> Answer:
    """The model reply as an `Answer`. Anything else is `InvalidAnswerError`."""
    try:
        if result.json_data is not None:
            return Answer.model_validate(result.json_data)
        return Answer.model_validate(json.loads(_FENCE.sub("", (result.text or "").strip())))
    except (json.JSONDecodeError, ValidationError) as error:
        raise InvalidAnswerError(str(error)) from error
