import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from excelrag.features.query.retrieval.query import normalise_query
from excelrag.llm.base import LLMClient, Message

Route = Literal["LOOKUP", "AGGREGATE", "HYBRID", "OUT_OF_SCOPE"]

# Architecture §8.1: rules first, a model second, and "not sure" is HYBRID (do both).
# "kitna" (how much) is not a rule word: "SKU-0012 ka stock kitna hai?" is a lookup.
_LATIN = re.compile(
    r"\b(total|sum|average|avg|mean|count|how many|number of|maximum|minimum|highest|lowest"
    r"|overall|kul|kitne|kitni sankhya)\b",
    re.IGNORECASE,
)
# A question for a set of rows ("list ...", "below ...") needs a filter over a whole table. Search
# returns text matches and cannot compare columns, so these questions also run the SQL tool.
_SET_OF_ROWS = re.compile(
    r"\b(list|show all|all the|which \w+ (have|are)|below|above|fails?"
    r"|more than|less than)\b",
    re.IGNORECASE,
)
_DEVANAGARI = ("कुल", "औसत", "कितने", "गिनती", "सबसे")  # words without a word edge: substring match

_PROMPT = (
    "Classify the question about the user's spreadsheets. LOOKUP: find one fact or a few rows. "
    "AGGREGATE: a total, count, average or other calculation over many rows. HYBRID: both. "
    "OUT_OF_SCOPE: nothing to do with spreadsheets. "
    'Return JSON: {"route": "...", "confidence": 0 to 1, "reason": "one line"}.'
)


class RouteDecision(BaseModel):
    route: Route
    confidence: float = Field(ge=0, le=1)
    reason: str = ""
    source: Literal["rules", "model"] = "rules"


class Router:
    def __init__(self, llm: LLMClient | None, threshold: float = 0.7) -> None:
        self._llm = llm
        self._threshold = threshold

    async def route(self, question: str) -> RouteDecision:
        has_words = bool(_LATIN.search(question)) or any(w in question for w in _DEVANAGARI)
        has_codes = bool(normalise_query(question).codes)
        if has_words and has_codes:
            return RouteDecision(route="HYBRID", confidence=0.9, reason="a code and a calculation")
        if has_words:
            return RouteDecision(route="AGGREGATE", confidence=0.85, reason="aggregation word")
        if has_codes:
            return RouteDecision(route="LOOKUP", confidence=0.9, reason="an exact code")
        if _SET_OF_ROWS.search(question):
            return RouteDecision(route="HYBRID", confidence=0.8, reason="a set of rows")
        return await self._ask_model(question)

    async def _ask_model(self, question: str) -> RouteDecision:
        unsure = RouteDecision(route="HYBRID", confidence=0.5, reason="no rule matched")
        if self._llm is None:
            return unsure
        reply = await self._llm.complete(
            [Message(role="system", content=_PROMPT), Message(role="user", content=question)],
            schema=RouteDecision,
        )
        try:
            data = reply.json_data if reply.json_data is not None else json.loads(reply.text or "")
            decision = RouteDecision.model_validate({**data, "source": "model"})
        except (json.JSONDecodeError, ValidationError, TypeError):
            return unsure
        if decision.confidence < self._threshold:
            return decision.model_copy(update={"route": "HYBRID", "reason": "model not sure"})
        return decision
