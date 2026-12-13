from decimal import Decimal

from pydantic import BaseModel

from excelrag.features.query.generation.answer import Claim
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.llm.base import Usage


class AnswerResult(BaseModel):
    """What the service returns: the final text, why it declined (if it did), and the sources
    that were put in the prompt (the citations `[S1]` point at these)."""

    text: str
    declined: bool
    decline_reason: str | None = None
    claims: list[Claim] = []
    sources: list[PromptSource] = []
    regenerated: bool = False  # the verifier failed once and the model answered again
    usage: Usage = Usage()
    cost_usd: Decimal | None = None
