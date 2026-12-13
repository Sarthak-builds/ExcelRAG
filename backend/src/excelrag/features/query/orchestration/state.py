from typing import Any

from pydantic import BaseModel

from excelrag.access.rule import SearchFilter
from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.retrieval.retriever import RetrievalResult
from excelrag.features.query.routing.plan import QueryPlan
from excelrag.features.query.routing.router import RouteDecision
from excelrag.features.query.sql.generate import SqlOutcome
from excelrag.llm.base import LLMResult, Message, Usage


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
    sql_failure: str = ""  # decline reason, when the tool ran and gave no result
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

    @property
    def sql_ok(self) -> bool | None:
        """One reading of the SQL outcome: None = the tool did not run, True = it gave a result,
        False = it ran and gave none (no tables, failed, no matching rows)."""
        if self.sql is not None:
            return True
        return False if self.sql_failure else None


Update = dict[str, Any]  # what a node returns: only the state fields it changes
