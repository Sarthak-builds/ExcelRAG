from typing import Any

from pydantic import BaseModel

from excelrag.generation.prompt import PromptSource
from excelrag.generation.result import AnswerResult
from excelrag.llm.base import LLMResult, Message, Usage
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.retriever import RetrievalResult
from excelrag.routing.plan import QueryPlan
from excelrag.routing.router import RouteDecision
from excelrag.tools.sql.generate import SqlOutcome


class QueryState(BaseModel):
    """The one state both graphs share. A node returns only the fields it changes.
    Fields are grouped by the node that sets them."""

    # input
    question: str
    user: SearchFilter | None = None
    # route
    route: RouteDecision | None = None
    # plan (only for AGGREGATE and HYBRID, and only when planning is on)
    plan: QueryPlan | None = None
    # retrieve
    found: RetrievalResult | None = None
    # sql
    sql: SqlOutcome | None = None
    sql_reason: str = ""  # why there is no `sql` (decline reason), when it was tried
    sql_tried: bool = False
    # assemble
    sources: list[PromptSource] = []
    top_score: float | None = None  # the best source score (for the decline threshold τ)
    # generate / verify (answer graph)
    messages: list[Message] = []
    attempts: int = 0
    failures: list[str] = []
    reply: LLMResult | None = None  # the last model reply (the retry prompt quotes it)
    usage: Usage = Usage()
    # output
    result: AnswerResult | None = None


Update = dict[str, Any]  # what a node returns: only the state fields it changes
